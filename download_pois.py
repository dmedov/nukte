"""Одноразовая выгрузка популярных мест (POI) Алматы из OSM в локальный GeoJSON.

Берём именованные объекты «куда ходят»: ТРЦ, рынки, вузы, больницы, парки,
стадионы, кинотеатры, музеи, станции, аэропорт, памятники. Для ways/relations
берём центр (out center). Результат — точки.
"""
import json
import sys
import time

import requests

import config

POI_FILTERS = [
    'nwr["shop"~"^(mall|department_store|supermarket|wholesale)$"]["name"]',
    'nwr["amenity"~"^(marketplace|university|college|hospital|clinic|cinema|theatre|library|bus_station|townhall|arts_centre)$"]["name"]',
    'nwr["leisure"~"^(park|stadium|sports_centre|water_park|ice_rink)$"]["name"]',
    'nwr["tourism"~"^(hotel|museum|attraction|zoo|theme_park)$"]["name"]',
    'nwr["railway"="station"]["name"]',
    'nwr["station"="subway"]["name"]',
    'nwr["aeroway"="aerodrome"]["name"]',
    'nwr["historic"~"^(monument|memorial)$"]["name"]',
]

POI_GEOJSON = config.DATA_DIR / "almaty_pois.geojson"


def build_query() -> str:
    s, w, n, e = config.ALMATY_BBOX
    body = "\n  ".join(f"{f}({s},{w},{n},{e});" for f in POI_FILTERS)
    return f"[out:json][timeout:300];\n(\n  {body}\n);\nout center;".strip()


def fetch() -> dict:
    query = build_query()
    last_err = None
    for url in config.OVERPASS_ENDPOINTS:
        try:
            print(f"[pois] запрос к {url} ...", flush=True)
            r = requests.post(url, data={"data": query}, timeout=320)
            if r.status_code == 200:
                return r.json()
            print(f"[pois]  -> HTTP {r.status_code}")
            last_err = f"HTTP {r.status_code}"
        except Exception as ex:  # noqa: BLE001
            print(f"[pois]  -> ошибка: {ex}")
            last_err = str(ex)
        time.sleep(2)
    raise RuntimeError(f"Overpass недоступен: {last_err}")


def to_geojson(osm: dict) -> dict:
    features = []
    for el in osm.get("elements", []):
        if "lat" in el and "lon" in el:
            lat, lon = el["lat"], el["lon"]
        elif "center" in el:
            lat, lon = el["center"]["lat"], el["center"]["lon"]
        else:
            continue
        tags = el.get("tags", {})
        kind = (tags.get("shop") or tags.get("amenity") or tags.get("leisure")
                or tags.get("tourism") or tags.get("railway") or tags.get("aeroway")
                or tags.get("historic") or tags.get("station") or "poi")
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {
                "name": tags.get("name"),
                "name:ru": tags.get("name:ru"),
                "name:kk": tags.get("name:kk"),
                "name:en": tags.get("name:en"),
                "brand": tags.get("brand"),
                "kind": kind,
            },
        })
    return {"type": "FeatureCollection", "features": features}


def main():
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    fc = to_geojson(fetch())
    n = len(fc["features"])
    if n == 0:
        print("[pois] 0 объектов", file=sys.stderr)
        sys.exit(1)
    with open(POI_GEOJSON, "w", encoding="utf-8") as f:
        json.dump(fc, f, ensure_ascii=False)
    print(f"[pois] сохранено {n} POI -> {POI_GEOJSON}")


if __name__ == "__main__":
    main()
