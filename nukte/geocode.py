"""Ядро: две улицы -> координата пересечения.

  1. каноникализация имён (нормализация + переименования);
  2. резолв имени -> геометрии (точно / вхождение токенов / fuzzy / латиница);
  3. геометрическое пересечение объединённых линий;
  4. разбор случаев (точка / много точек / перекрытие / нет пересечения);
  5. confidence.
"""
import math
import pickle
from dataclasses import dataclass, field, asdict
from typing import List, Optional

from rapidfuzz import process, fuzz
from shapely.geometry import Point, MultiPoint, LineString
from shapely.ops import unary_union, nearest_points

from . import config
from .cities import DEFAULT_CITY
from .normalize import canonical_name, normalize_name
from .translit import to_latin_key

_CACHE = {}


def _load(city: str = DEFAULT_CITY):
    city = (city or DEFAULT_CITY).lower()
    if city not in _CACHE:
        with open(config.street_index(city), "rb") as f:
            data = pickle.load(f)
        # латинские ключи для матчинга латиницы на входе
        data["keys_latin"] = {k: to_latin_key(k) for k in data["keys"]}
        _CACHE[city] = data
    return _CACHE[city]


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
    city: str = DEFAULT_CITY
    matched_keys: List[str] = field(default_factory=list)
    display: List[str] = field(default_factory=list)
    best_display: str = ""
    score: float = 0.0
    n_segments: int = 0
    alternatives: List[str] = field(default_factory=list)
    found: bool = False


@dataclass
class GeocodeResult:
    found: bool
    lat: Optional[float] = None
    lon: Optional[float] = None
    confidence: str = "none"     # high / medium / low / none
    method: str = ""
    city: str = DEFAULT_CITY
    street_a: Optional[dict] = None
    street_b: Optional[dict] = None
    candidates: List[dict] = field(default_factory=list)
    note: str = ""
    source: str = "osm"          # osm / provider:<name>

    def to_dict(self):
        return asdict(self)


def _is_subseq(hay: List[str], needle: List[str]) -> bool:
    n = len(needle)
    if n == 0 or n > len(hay):
        return False
    return any(hay[i:i + n] == needle for i in range(len(hay) - n + 1))


def _choose_display(canon: str, displays: List[str]) -> str:
    if not displays:
        return canon
    direct = [d for d in displays if normalize_name(d) == canon]
    pool = direct or displays
    return min(pool, key=len)


def _cluster_points(pts: List[Point], radius_m: float) -> List[List[Point]]:
    clusters: List[List[Point]] = []
    for p in pts:
        for cl in clusters:
            c = cl[0]
            if haversine_m(p.x, p.y, c.x, c.y) <= radius_m:
                cl.append(p)
                break
        else:
            clusters.append([p])
    return clusters


def resolve_street(name: str, city: str = DEFAULT_CITY) -> StreetMatch:
    city = (city or DEFAULT_CITY).lower()
    data = _load(city)
    index, keys = data["index"], data["keys"]
    canon = canonical_name(name, city)
    sm = StreetMatch(query=name, canonical=canon, matched_key=None, city=city)
    if not canon:
        return sm

    qtok = canon.split()
    matched = []   # [(key, score)]

    if canon in index:
        matched.append((canon, 100.0))

    # вхождение токенов: «Макатаева» в «Мукагали Макатаева» и наоборот
    for k in keys:
        if k == canon:
            continue
        ktok = k.split()
        if _is_subseq(ktok, qtok):
            matched.append((k, 95.0))
        elif _is_subseq(qtok, ktok):
            matched.append((k, 90.0))

    # fuzzy по кириллице
    if not matched:
        fz = process.extract(canon, keys, scorer=fuzz.WRatio, limit=config.FUZZY_TOPK)
        if fz:
            sm.alternatives = [m[0] for m in fz]
            if fz[0][1] >= config.FUZZY_THRESHOLD:
                matched.append((fz[0][0], float(fz[0][1])))

    # фолбэк по латинице (ввод латиницей: Dostyk, Abaya)
    if not matched:
        qlat = to_latin_key(name)
        if qlat:
            lat_map = data["keys_latin"]
            fz = process.extract(qlat, lat_map, scorer=fuzz.WRatio,
                                 limit=config.FUZZY_TOPK)
            # process.extract по dict возвращает (value, score, key)
            if fz and fz[0][1] >= config.FUZZY_THRESHOLD:
                best_key = fz[0][2]
                matched.append((best_key, float(fz[0][1])))
                sm.alternatives = sm.alternatives or [m[2] for m in fz]

    if not matched:
        return sm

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
    data = _load(sm.city)
    keys = sm.matched_keys or ([sm.matched_key] if sm.matched_key else [])
    geoms = [g for k in keys for g in data["index"][k]]
    return unary_union(geoms)


def _extract_points(geom) -> List[Point]:
    pts = []
    if geom.is_empty:
        return pts
    gt = geom.geom_type
    if gt == "Point":
        pts.append(geom)
    elif gt == "MultiPoint":
        pts.extend(list(geom.geoms))
    elif gt in ("LineString", "MultiLineString"):
        pts.append(geom.centroid)
    elif gt == "GeometryCollection":
        for g in geom.geoms:
            pts.extend(_extract_points(g))
    return pts


def geocode(street_a: str, street_b: str, city: str = DEFAULT_CITY) -> GeocodeResult:
    city = (city or DEFAULT_CITY).lower()
    sm_a = resolve_street(street_a, city)
    sm_b = resolve_street(street_b, city)
    res = GeocodeResult(found=False, city=city,
                        street_a=asdict(sm_a), street_b=asdict(sm_b))

    if not sm_a.found or not sm_b.found:
        miss = []
        if not sm_a.found:
            miss.append(f"'{street_a}'")
        if not sm_b.found:
            miss.append(f"'{street_b}'")
        res.note = f"Не найдена улица: {', '.join(miss)}"
        return res

    ga, gb = _geom_for(sm_a), _geom_for(sm_b)
    pts = _extract_points(ga.intersection(gb))
    fuzzy_used = sm_a.score < 100 or sm_b.score < 100

    if pts:
        res.found = True
        clusters = _cluster_points(pts, config.CLUSTER_RADIUS_M)
        clusters.sort(key=len, reverse=True)
        centroids = [MultiPoint(cl).centroid if len(cl) > 1 else cl[0] for cl in clusters]
        res.candidates = [{"lat": c.y, "lon": c.x, "points": len(cl)}
                          for c, cl in zip(centroids, clusters)]
        chosen = centroids[0]
        res.lat, res.lon = chosen.y, chosen.x
        if len(clusters) == 1:
            res.method = "intersection"
            res.confidence = "medium" if fuzzy_used else "high"
        else:
            res.method = "intersection_ambiguous"
            res.confidence = "low"
            res.note = (f"Найдено {len(clusters)} разных мест пересечения "
                        f"(вероятно, несколько улиц с одинаковым названием). "
                        f"Возвращено крупнейшее скопление; остальные — в candidates.")
        return res

    pa, pb = nearest_points(ga, gb)
    dist = haversine_m(pa.x, pa.y, pb.x, pb.y)
    mid = LineString([pa, pb]).interpolate(0.5, normalized=True)
    res.found = True
    res.method = "nearest_approach"
    res.confidence = "low"
    res.lat, res.lon = mid.y, mid.x
    res.candidates = [{"lat": mid.y, "lon": mid.x}]
    res.note = (f"Улицы не пересекаются. Возвращена середина ближайшего сближения "
                f"(расстояние между улицами ~{dist:.0f} м).")
    return res
