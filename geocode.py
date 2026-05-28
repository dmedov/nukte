"""Ядро геокодера: две улицы -> координата пересечения (Алматы, B1).

Логика:
  1. каноникализация имён (нормализация + переименования);
  2. резолв каждого имени в набор геометрий (точное совпадение -> fuzzy);
  3. геометрическое пересечение объединённых линий;
  4. разбор случаев (точка / много точек / перекрытие / нет пересечения);
  5. расчёт confidence.
"""
import math
import pickle
from dataclasses import dataclass, field, asdict
from typing import List, Optional

from rapidfuzz import process, fuzz
from shapely.geometry import (
    Point, MultiPoint, LineString, MultiLineString, GeometryCollection,
)
from shapely.ops import unary_union, nearest_points

import config
from normalize import canonical_name, normalize_name

# Точки пересечения ближе этого расстояния считаем одной реальной развязкой
# (раздельные проезжие части, параллельные дублёры). Дальше — разные места
# (вероятно, несколько улиц с одинаковым названием).
CLUSTER_RADIUS_M = 300.0

_CACHE = None


def _load():
    global _CACHE
    if _CACHE is None:
        with open(config.INDEX_FILE, "rb") as f:
            _CACHE = pickle.load(f)
    return _CACHE


def haversine_m(lon1, lat1, lon2, lat2) -> float:
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


@dataclass
class StreetMatch:
    query: str
    canonical: str
    matched_key: Optional[str]
    matched_keys: List[str] = field(default_factory=list)  # все совпавшие ключи
    display: List[str] = field(default_factory=list)
    best_display: str = ""
    score: float = 0.0          # 100 = точное, <100 = fuzzy
    n_segments: int = 0
    alternatives: List[str] = field(default_factory=list)
    found: bool = False


def _is_subseq(hay: List[str], needle: List[str]) -> bool:
    """needle — непрерывная подпоследовательность токенов hay."""
    n = len(needle)
    if n == 0 or n > len(hay):
        return False
    for i in range(len(hay) - n + 1):
        if hay[i:i + n] == needle:
            return True
    return False


def _choose_display(canon: str, displays: List[str]) -> str:
    """Из вариантов имени выбрать «лучшее» для показа.

    Предпочитаем актуальное название (его нормализация совпадает с
    каноническим ключом напрямую, а не через карту переименований).
    """
    if not displays:
        return canon
    direct = [d for d in displays if normalize_name(d) == canon]
    pool = direct or displays
    # самое короткое из подходящих — обычно чистое «Абая», а не «Абая ул.»
    return min(pool, key=len)


def _cluster_points(pts: List[Point], radius_m: float) -> List[List[Point]]:
    """Жадная кластеризация точек по гаверсину."""
    clusters: List[List[Point]] = []
    for p in pts:
        placed = False
        for cl in clusters:
            c = cl[0]
            if haversine_m(p.x, p.y, c.x, c.y) <= radius_m:
                cl.append(p)
                placed = True
                break
        if not placed:
            clusters.append([p])
    return clusters


@dataclass
class GeocodeResult:
    found: bool
    lat: Optional[float] = None
    lon: Optional[float] = None
    confidence: str = "none"     # high / medium / low / none
    method: str = ""
    street_a: Optional[dict] = None
    street_b: Optional[dict] = None
    candidates: List[dict] = field(default_factory=list)
    note: str = ""

    def to_dict(self):
        return asdict(self)


def resolve_street(name: str) -> StreetMatch:
    data = _load()
    index, keys = data["index"], data["keys"]
    canon = canonical_name(name)
    sm = StreetMatch(query=name, canonical=canon, matched_key=None)

    if not canon:
        return sm

    qtok = canon.split()
    matched = []   # [(key, score)]

    # 1) точное совпадение
    if canon in index:
        matched.append((canon, 100.0))

    # 2) вхождение токенов: запрос внутри ключа («Макатаева» в «Мукагали
    #    Макатаева») или ключ внутри запроса (пользователь дал полное имя).
    for k in keys:
        if k == canon:
            continue
        ktok = k.split()
        if _is_subseq(ktok, qtok):
            matched.append((k, 95.0))
        elif _is_subseq(qtok, ktok):
            matched.append((k, 90.0))

    # 3) fuzzy, только если ничего не совпало по токенам
    if not matched:
        fz = process.extract(canon, keys, scorer=fuzz.WRatio, limit=config.FUZZY_TOPK)
        if fz:
            sm.alternatives = [m[0] for m in fz]
            if fz[0][1] >= config.FUZZY_THRESHOLD:
                matched.append((fz[0][0], float(fz[0][1])))

    if not matched:
        return sm

    # приоритет ключа для отображения: точный -> наибольший score
    matched.sort(key=lambda x: x[1], reverse=True)
    primary = matched[0][0]
    sm.matched_keys = [k for k, _ in matched]
    sm.matched_key = primary
    sm.score = matched[0][1]
    sm.display = sorted({d for k, _ in matched for d in data["display"].get(k, [])})
    sm.best_display = _choose_display(canon, sm.display) or _choose_display(primary, sm.display)
    sm.n_segments = sum(len(index[k]) for k, _ in matched)
    sm.found = True
    return sm


def _geom_for(sm: StreetMatch):
    data = _load()
    keys = sm.matched_keys or ([sm.matched_key] if sm.matched_key else [])
    geoms = [g for k in keys for g in data["index"][k]]
    return unary_union(geoms)


def _extract_points(geom) -> List[Point]:
    """Собрать точечные пересечения из любого результата intersection()."""
    pts = []
    if geom.is_empty:
        return pts
    gt = geom.geom_type
    if gt == "Point":
        pts.append(geom)
    elif gt == "MultiPoint":
        pts.extend(list(geom.geoms))
    elif gt in ("LineString", "MultiLineString"):
        # улицы накладываются отрезком (общий участок) -> берём центроид
        pts.append(geom.centroid)
    elif gt == "GeometryCollection":
        for g in geom.geoms:
            pts.extend(_extract_points(g))
    return pts


def geocode(street_a: str, street_b: str) -> GeocodeResult:
    sm_a = resolve_street(street_a)
    sm_b = resolve_street(street_b)

    res = GeocodeResult(found=False, street_a=asdict(sm_a), street_b=asdict(sm_b))

    if not sm_a.found or not sm_b.found:
        miss = []
        if not sm_a.found:
            miss.append(f"'{street_a}'")
        if not sm_b.found:
            miss.append(f"'{street_b}'")
        res.note = f"Не найдена улица: {', '.join(miss)}"
        return res

    ga, gb = _geom_for(sm_a), _geom_for(sm_b)
    inter = ga.intersection(gb)
    pts = _extract_points(inter)

    # confidence по качеству матчинга
    fuzzy_used = sm_a.score < 100 or sm_b.score < 100

    if pts:
        res.found = True
        clusters = _cluster_points(pts, CLUSTER_RADIUS_M)
        # сортируем: сначала самые «плотные» (больше точек) скопления
        clusters.sort(key=len, reverse=True)
        cluster_centroids = [MultiPoint(cl).centroid if len(cl) > 1 else cl[0]
                             for cl in clusters]
        res.candidates = [{"lat": c.y, "lon": c.x, "points": len(cl)}
                          for c, cl in zip(cluster_centroids, clusters)]
        chosen = cluster_centroids[0]
        res.lat, res.lon = chosen.y, chosen.x

        if len(clusters) == 1:
            # одно место (возможно, раздельные проезжие части) — чистое пересечение
            res.method = "intersection"
            res.confidence = "medium" if fuzzy_used else "high"
        else:
            # несколько разнесённых мест — вероятно, одноимённые улицы
            res.method = "intersection_ambiguous"
            res.confidence = "low"
            res.note = (
                f"Найдено {len(clusters)} разных мест пересечения "
                f"(вероятно, несколько улиц с одинаковым названием). "
                f"Возвращено крупнейшее скопление; остальные — в candidates."
            )
        return res

    # пересечения нет -> ближайшее сближение двух улиц
    pa, pb = nearest_points(ga, gb)
    dist = haversine_m(pa.x, pa.y, pb.x, pb.y)
    mid = LineString([pa, pb]).interpolate(0.5, normalized=True)
    res.found = True
    res.method = "nearest_approach"
    res.confidence = "low"
    res.lat, res.lon = mid.y, mid.x
    res.candidates = [{"lat": mid.y, "lon": mid.x}]
    res.note = (
        f"Улицы не пересекаются. Возвращена середина ближайшего сближения "
        f"(расстояние между улицами ~{dist:.0f} м)."
    )
    return res
