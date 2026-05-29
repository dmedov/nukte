"""Геокодер «микрорайон (+ дом)»: «мкр Аксай-3», «Самал-2 дом 33».

Очень частый для Алматы тип адреса. Резолвит мкр в точку (центр района).
Дом-уровень требует данных addr:housenumber (опционально, если выгружены).
"""
import pickle
from dataclasses import asdict

from rapidfuzz import fuzz

from . import config
from .cities import DEFAULT_CITY
from .translit import to_latin_key
from .geocode import GeocodeResult, haversine_m

_CACHE = {}


def _load(city: str = DEFAULT_CITY):
    city = (city or DEFAULT_CITY).lower()
    if city not in _CACHE:
        f = config.places_index(city)
        if not f.exists():
            _CACHE[city] = []
        else:
            with open(f, "rb") as fh:
                _CACHE[city] = pickle.load(fh)
    return _CACHE[city]


def resolve_microdistrict(name: str, city: str = DEFAULT_CITY):
    """[{name, lat, lon, score}] кандидатов-микрорайонов."""
    places = _load(city)
    q = to_latin_key(name)
    out = []
    if not q:
        return out
    for pl in places:
        nm = pl["latin"]
        if f" {q} " in f" {nm} ":
            score = 100.0
        else:
            score = fuzz.token_set_ratio(q, nm) * 0.95
        if score >= config.PLACE_FUZZY_THRESHOLD:
            out.append({"name": pl["name"], "lat": pl["lat"], "lon": pl["lon"],
                        "score": round(score, 1)})
    out.sort(key=lambda c: c["score"], reverse=True)
    return out


def geocode_microdistrict(mkr: str, house=None, city: str = DEFAULT_CITY) -> GeocodeResult:
    city = (city or DEFAULT_CITY).lower()
    cands = resolve_microdistrict(mkr, city)
    res = GeocodeResult(found=False, city=city)
    res.street_a = {"query": mkr, "house": house, "candidates": cands[:8]}

    if not cands:
        res.note = (f"Микрорайон не найден: '{mkr}'. "
                    f"(нет данных places для города '{city}'?)"
                    if not _load(city) else f"Микрорайон не найден: '{mkr}'.")
        return res

    top = cands[0]
    res.found = True
    res.lat, res.lon = top["lat"], top["lon"]
    res.candidates = cands[:8]
    res.method = "microdistrict"
    # центр района — это всегда приближение
    res.confidence = "medium" if top["score"] >= 100 else "low"
    note = f"Центр микрорайона «{top['name']}» (приближение)."
    if house:
        note += (f" Дом {house} не локализован: нужны данные addr:housenumber "
                 f"(не выгружены).")
        res.confidence = "low"
    res.note = note
    return res
