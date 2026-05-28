"""Одноразовая выгрузка всех улиц Алматы из OSM в локальный GeoJSON.

Это шаг создания ЛОКАЛЬНОГО слепка OSM (вариант B1). После него весь
геокодинг работает офлайн по локальному индексу. Источник — Overpass
(используется один раз как «кран» к данным OSM); при желании файл можно
заменить на выгрузку из Geofabrik PBF без изменения остального кода.
"""
import json
import sys
import time

import requests

import config


def build_query() -> str:
    s, w, n, e = config.ALMATY_BBOX
    types = "|".join(config.HIGHWAY_TYPES)
    return f"""
[out:json][timeout:300];
way["highway"~"^({types})$"]["name"]({s},{w},{n},{e});
out geom;
""".strip()


def fetch() -> dict:
    query = build_query()
    last_err = None
    for url in config.OVERPASS_ENDPOINTS:
        try:
            print(f"[download] запрос к {url} ...", flush=True)
            r = requests.post(url, data={"data": query}, timeout=320)
            if r.status_code == 200:
                return r.json()
            print(f"[download]  -> HTTP {r.status_code}, пробую следующий endpoint")
            last_err = f"HTTP {r.status_code}"
        except Exception as ex:  # noqa: BLE001
            print(f"[download]  -> ошибка: {ex}")
            last_err = str(ex)
        time.sleep(2)
    raise RuntimeError(f"Все Overpass endpoints недоступны: {last_err}")


def to_geojson(osm: dict) -> dict:
    features = []
    for el in osm.get("elements", []):
        if el.get("type") != "way":
            continue
        geom = el.get("geometry")
        if not geom or len(geom) < 2:
            continue
        coords = [[pt["lon"], pt["lat"]] for pt in geom]
        tags = el.get("tags", {})
        features.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": coords},
            "properties": {
                "id": el.get("id"),
                "name": tags.get("name"),
                "name:ru": tags.get("name:ru"),
                "name:kk": tags.get("name:kk"),
                "highway": tags.get("highway"),
            },
        })
    return {"type": "FeatureCollection", "features": features}


def main():
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    osm = fetch()
    fc = to_geojson(osm)
    n = len(fc["features"])
    if n == 0:
        print("[download] ВНИМАНИЕ: получено 0 объектов", file=sys.stderr)
        sys.exit(1)
    with open(config.RAW_GEOJSON, "w", encoding="utf-8") as f:
        json.dump(fc, f, ensure_ascii=False)
    print(f"[download] сохранено {n} участков улиц -> {config.RAW_GEOJSON}")


if __name__ == "__main__":
    main()
