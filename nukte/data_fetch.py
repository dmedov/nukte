"""Выгрузка данных OSM в локальные GeoJSON (по городу). Один раз.

Создаёт локальный слепок OSM. Дальше геокодинг работает офлайн.
Источник — Overpass (как «кран» к данным OSM, лицензия ODbL).
"""
import json
import sys
import time

import requests

from . import config
from .cities import get_city, DEFAULT_CITY

_POI_FILTERS = [
    'nwr["shop"~"^(mall|department_store|supermarket|wholesale)$"]["name"]',
    'nwr["amenity"~"^(marketplace|university|college|hospital|clinic|cinema|theatre|library|bus_station|townhall|arts_centre)$"]["name"]',
    'nwr["leisure"~"^(park|stadium|sports_centre|water_park|ice_rink)$"]["name"]',
    'nwr["tourism"~"^(hotel|museum|attraction|zoo|theme_park)$"]["name"]',
    'nwr["railway"="station"]["name"]',
    'nwr["station"="subway"]["name"]',
    'nwr["aeroway"="aerodrome"]["name"]',
    'nwr["historic"~"^(monument|memorial)$"]["name"]',
]


def _run(query: str) -> dict:
    last = None
    for url in config.OVERPASS_ENDPOINTS:
        try:
            print(f"[fetch] {url}", flush=True)
            r = requests.post(url, data={"data": query}, timeout=320)
            if r.status_code == 200:
                return r.json()
            print(f"[fetch]  -> HTTP {r.status_code}")
            last = f"HTTP {r.status_code}"
        except Exception as ex:  # noqa: BLE001
            print(f"[fetch]  -> {ex}")
            last = str(ex)
        time.sleep(2)
    raise RuntimeError(f"Overpass недоступен: {last}")


def _save(fc: dict, path):
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    n = len(fc["features"])
    if n == 0:
        print(f"[fetch] 0 объектов для {path.name}", file=sys.stderr)
        return 0
    with open(path, "w", encoding="utf-8") as f:
        json.dump(fc, f, ensure_ascii=False)
    print(f"[fetch] {n} -> {path}")
    return n


def fetch_streets(city: str = DEFAULT_CITY):
    s, w, n, e = get_city(city)["bbox"]
    types = "|".join(config.HIGHWAY_TYPES)
    q = f'[out:json][timeout:300];way["highway"~"^({types})$"]["name"]({s},{w},{n},{e});out geom;'
    osm = _run(q)
    feats = []
    for el in osm.get("elements", []):
        g = el.get("geometry")
        if el.get("type") != "way" or not g or len(g) < 2:
            continue
        t = el.get("tags", {})
        feats.append({"type": "Feature",
                      "geometry": {"type": "LineString",
                                   "coordinates": [[p["lon"], p["lat"]] for p in g]},
                      "properties": {"name": t.get("name"), "name:ru": t.get("name:ru"),
                                     "name:kk": t.get("name:kk"), "highway": t.get("highway")}})
    return _save({"type": "FeatureCollection", "features": feats}, config.streets_geojson(city))


def _points_from(osm: dict, kinds):
    feats = []
    for el in osm.get("elements", []):
        if "lat" in el and "lon" in el:
            lat, lon = el["lat"], el["lon"]
        elif "center" in el:
            lat, lon = el["center"]["lat"], el["center"]["lon"]
        else:
            continue
        t = el.get("tags", {})
        kind = next((t[k] for k in kinds if k in t), "poi")
        feats.append({"type": "Feature",
                      "geometry": {"type": "Point", "coordinates": [lon, lat]},
                      "properties": {"name": t.get("name"), "name:ru": t.get("name:ru"),
                                     "name:kk": t.get("name:kk"), "name:en": t.get("name:en"),
                                     "brand": t.get("brand"), "kind": kind}})
    return feats


def fetch_pois(city: str = DEFAULT_CITY):
    s, w, n, e = get_city(city)["bbox"]
    body = "\n".join(f"{f}({s},{w},{n},{e});" for f in _POI_FILTERS)
    osm = _run(f"[out:json][timeout:300];({body});out center;")
    feats = _points_from(osm, ("shop", "amenity", "leisure", "tourism",
                               "railway", "aeroway", "historic", "station"))
    return _save({"type": "FeatureCollection", "features": feats}, config.pois_geojson(city))


def fetch_places(city: str = DEFAULT_CITY):
    """Микрорайоны/жилмассивы: place=suburb|neighbourhood|quarter."""
    s, w, n, e = get_city(city)["bbox"]
    q = (f'[out:json][timeout:300];'
         f'nwr["place"~"^(suburb|neighbourhood|quarter|allotments)$"]["name"]({s},{w},{n},{e});'
         f'out center;')
    osm = _run(q)
    feats = _points_from(osm, ("place",))
    return _save({"type": "FeatureCollection", "features": feats}, config.places_geojson(city))


def fetch_all(city: str = DEFAULT_CITY):
    fetch_streets(city)
    fetch_pois(city)
    fetch_places(city)


if __name__ == "__main__":
    fetch_all(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CITY)
