"""Геокодер «улица + популярное место»: например «на Макатаева возле Меги».

Логика:
  1. место (POI) резолвится по латинскому ключу (мега<->MEGA) + синонимы;
  2. если задана улица — из кандидатов-мест берём ближайший к этой улице
     (это разрешает неоднозначность: Мег в Алматы несколько);
  3. возвращаем точку НА улице, ближайшую к месту («на Макатаева возле Меги»);
  4. если улицы нет — возвращаем само место.
"""
import json
import pickle

from rapidfuzz import fuzz
from shapely.geometry import Point

import config
from translit import to_latin_key
from geocode import resolve_street, _geom_for, haversine_m, GeocodeResult
from dataclasses import asdict

POI_INDEX = config.DATA_DIR / "poi_index.pkl"
ALIASES_FILE = config.DATA_DIR / "almaty_places_aliases.json"

PLACE_FUZZY_THRESHOLD = 80
NEAR_STREET_HIGH_M = 200      # место практически на улице
NEAR_STREET_OK_M = 600        # место рядом с улицей

_POIS = None
_ALIASES = None


def _load():
    global _POIS, _ALIASES
    if _POIS is None:
        with open(POI_INDEX, "rb") as f:
            _POIS = pickle.load(f)
        if ALIASES_FILE.exists():
            with open(ALIASES_FILE, encoding="utf-8") as f:
                _ALIASES = json.load(f).get("aliases", {})
        else:
            _ALIASES = {}
    return _POIS, _ALIASES


def _query_terms(place: str):
    """Из запроса -> список латинских терминов для поиска (с учётом синонимов)."""
    _, aliases = _load()
    key = " ".join(place.lower().split())
    targets = aliases.get(key, [place])
    terms = {to_latin_key(t) for t in targets}
    terms.add(to_latin_key(place))
    return {t for t in terms if t}


def resolve_place(place: str):
    """Вернуть кандидатов-мест: [{name, lat, lon, kind, score}], отсортировано."""
    pois, _ = _load()
    terms = _query_terms(place)
    out = []
    for poi in pois:
        names_latin = poi["latin"].split(" | ")
        best = 0.0
        for term in terms:
            for nm in names_latin:
                if term and f" {term} " in f" {nm} ":
                    best = max(best, 100.0)          # совпадение по целым токенам
                else:
                    best = max(best, fuzz.token_set_ratio(term, nm) * 0.9)
        if best >= PLACE_FUZZY_THRESHOLD:
            out.append({"name": poi["name"], "lat": poi["lat"], "lon": poi["lon"],
                        "kind": poi["kind"], "score": round(best, 1)})
    out.sort(key=lambda c: c["score"], reverse=True)
    return out


def geocode_street_place(street: str, place: str) -> GeocodeResult:
    sm = resolve_street(street) if street else None
    cands = resolve_place(place)

    res = GeocodeResult(found=False)
    res.street_b = {"query": place, "candidates": cands[:8]}
    if sm is not None:
        res.street_a = asdict(sm)

    if not cands:
        res.note = f"Место не найдено: '{place}'"
        return res

    # Улицы нет -> возвращаем само место (лучший кандидат).
    if sm is None or not sm.found:
        top = cands[0]
        res.found = True
        res.lat, res.lon = top["lat"], top["lon"]
        res.method = "place_only"
        res.confidence = "medium" if len(cands) == 1 or top["score"] >= 100 else "low"
        res.candidates = cands[:8]
        res.note = f"Улица не задана/не найдена. Возвращено место: {top['name']}."
        if street:
            res.note += f" (улицу '{street}' распознать не удалось)"
        return res

    # Есть улица: среди НАИБОЛЕЕ релевантных по имени кандидатов берём
    # ближайшего к улице (иначе случайный слабый POI у улицы перебьёт верный).
    top_score = cands[0]["score"]
    pool = [c for c in cands if c["score"] >= top_score - 1]

    line = _geom_for(sm)
    scored = []
    for c in pool:
        pt = Point(c["lon"], c["lat"])
        on_street = line.interpolate(line.project(pt))
        dist = haversine_m(pt.x, pt.y, on_street.x, on_street.y)
        scored.append((dist, c, on_street))
    scored.sort(key=lambda x: x[0])
    dist, chosen, on_street = scored[0]

    res.found = True
    res.method = "street_near_place"
    res.lat, res.lon = on_street.y, on_street.x
    res.candidates = [{"lat": on_street.y, "lon": on_street.x,
                       "place": chosen["name"], "dist_to_street_m": round(dist)}]

    fuzzy_street = sm.score < 100
    if dist <= NEAR_STREET_HIGH_M:
        res.confidence = "medium" if fuzzy_street else "high"
    elif dist <= NEAR_STREET_OK_M:
        res.confidence = "low"
    else:
        res.confidence = "low"
        res.note = (f"ВНИМАНИЕ: «{chosen['name']}» в ~{dist:.0f} м от улицы "
                    f"'{sm.best_display}' — возможно, место не на этой улице.")
    if not res.note:
        res.note = (f"Точка на улице {sm.best_display}, ближайшая к «{chosen['name']}» "
                    f"(~{dist:.0f} м).")
    return res
