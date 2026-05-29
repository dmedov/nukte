"""Геокодер «улица + место»: «на Макатаева возле Меги».

  1. место (POI) резолвится по латинскому ключу (мега<->MEGA) + синонимы;
  2. при заданной улице из лучших по имени кандидатов берём ближайший к ней;
  3. возвращаем точку НА улице, ближайшую к месту;
  4. без улицы — само место.
"""
import json
import pickle
from dataclasses import asdict

from rapidfuzz import fuzz
from shapely.geometry import Point

from . import config
from .cities import DEFAULT_CITY
from .translit import to_latin_key
from .geocode import resolve_street, _geom_for, haversine_m, GeocodeResult

_CACHE = {}


def _load(city: str = DEFAULT_CITY):
    city = (city or DEFAULT_CITY).lower()
    if city not in _CACHE:
        with open(config.poi_index(city), "rb") as f:
            pois = pickle.load(f)
        af = config.aliases_file(city)
        aliases = {}
        if af.exists():
            with open(af, encoding="utf-8") as fh:
                aliases = json.load(fh).get("aliases", {})
        _CACHE[city] = (pois, aliases)
    return _CACHE[city]


def _stem(t: str) -> str:
    # грубый стем: срезаем один конечный гласный (мега/меги/мегу -> мег)
    return t[:-1] if len(t) > 3 and t[-1] in "aeiouy" else t


def _stems(latin: str):
    return [_stem(t) for t in latin.split() if t]


def _contig(hay, needle) -> bool:
    n = len(needle)
    if n == 0 or n > len(hay):
        return False
    return any(hay[i:i + n] == needle for i in range(len(hay) - n + 1))


def _query_terms(place: str, city: str):
    _, aliases = _load(city)
    key = " ".join(place.lower().split())
    targets = aliases.get(key, [place])
    terms = {to_latin_key(t) for t in targets}
    terms.add(to_latin_key(place))
    return {t for t in terms if t}


def resolve_place(place: str, city: str = DEFAULT_CITY):
    """[{name, lat, lon, kind, score}], отсортировано по score.

    Матч по стем-токенам в латинском ключе: устойчив к склонениям
    (возле «Меги» -> «Mega») и к смеси кириллицы/латиницы.
    """
    pois, _ = _load(city)
    terms = _query_terms(place, city)
    term_stems = [_stems(t) for t in terms if t]
    out = []
    for poi in pois:
        names_latin = poi["latin"].split(" | ")
        name_stems = [_stems(nm) for nm in names_latin]
        best = 0.0
        for ts in term_stems:
            for ns, nm in zip(name_stems, names_latin):
                if _contig(ns, ts):
                    best = max(best, 100.0)
                else:
                    best = max(best, fuzz.token_set_ratio(" ".join(ts), nm) * 0.9)
        if best >= config.PLACE_FUZZY_THRESHOLD:
            out.append({"name": poi["name"], "lat": poi["lat"], "lon": poi["lon"],
                        "kind": poi["kind"], "score": round(best, 1)})
    out.sort(key=lambda c: c["score"], reverse=True)
    return out


def geocode_street_place(street: str, place: str, city: str = DEFAULT_CITY) -> GeocodeResult:
    city = (city or DEFAULT_CITY).lower()
    sm = resolve_street(street, city) if street else None
    cands = resolve_place(place, city)

    res = GeocodeResult(found=False, city=city)
    res.street_b = {"query": place, "candidates": cands[:8]}
    if sm is not None:
        res.street_a = asdict(sm)

    if not cands:
        res.note = f"Место не найдено: '{place}'"
        return res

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
    if dist <= config.NEAR_STREET_HIGH_M:
        res.confidence = "medium" if fuzzy_street else "high"
    elif dist <= config.NEAR_STREET_OK_M:
        res.confidence = "low"
    else:
        res.confidence = "low"
        res.note = (f"ВНИМАНИЕ: «{chosen['name']}» в ~{dist:.0f} м от улицы "
                    f"'{sm.best_display}' — возможно, место не на этой улице.")
    if not res.note:
        res.note = (f"Точка на улице {sm.best_display}, ближайшая к «{chosen['name']}» "
                    f"(~{dist:.0f} м).")
    return res
