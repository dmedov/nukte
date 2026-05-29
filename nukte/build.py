"""Построение локальных индексов из GeoJSON-слепков (по городу)."""
import json
import pickle
import sys
from collections import defaultdict

from shapely.geometry import LineString

from . import config
from .cities import DEFAULT_CITY
from .normalize import canonical_name
from .translit import to_latin_key


def build_streets(city: str = DEFAULT_CITY):
    src = config.streets_geojson(city)
    if not src.exists():
        raise SystemExit(f"Нет {src}. Сначала выгрузи данные (fetch).")
    with open(src, encoding="utf-8") as f:
        fc = json.load(f)
    index, display = defaultdict(list), defaultdict(set)
    for feat in fc["features"]:
        coords = feat["geometry"]["coordinates"]
        if not coords or len(coords) < 2:
            continue
        try:
            line = LineString(coords)
        except Exception:  # noqa: BLE001
            continue
        p = feat["properties"]
        names = {p.get(k) for k in ("name", "name:ru", "name:kk")} - {None}
        for nm in names:
            key = canonical_name(nm, city)
            if key:
                index[key].append(line)
                display[key].add(nm)
    payload = {"index": dict(index),
               "display": {k: sorted(v) for k, v in display.items()},
               "keys": sorted(index.keys())}
    with open(config.street_index(city), "wb") as f:
        pickle.dump(payload, f)
    print(f"[build] улиц: {len(payload['keys'])} -> {config.street_index(city)}")


def _build_points(src, dst, label):
    if not src.exists():
        print(f"[build] нет {src}, пропуск {label}")
        return
    with open(src, encoding="utf-8") as f:
        fc = json.load(f)
    items = []
    for feat in fc["features"]:
        p = feat["properties"]
        names = [p.get(k) for k in ("name", "name:ru", "name:kk", "name:en", "brand")]
        names = [n for n in names if n]
        if not names:
            continue
        lon, lat = feat["geometry"]["coordinates"]
        items.append({"name": names[0], "kind": p.get("kind", label),
                      "lat": lat, "lon": lon,
                      "latin": " | ".join(to_latin_key(n) for n in names)})
    with open(dst, "wb") as f:
        pickle.dump(items, f)
    print(f"[build] {label}: {len(items)} -> {dst}")


def build_pois(city: str = DEFAULT_CITY):
    _build_points(config.pois_geojson(city), config.poi_index(city), "poi")


def build_places(city: str = DEFAULT_CITY):
    _build_points(config.places_geojson(city), config.places_index(city), "place")


def build_all(city: str = DEFAULT_CITY):
    build_streets(city)
    build_pois(city)
    build_places(city)


if __name__ == "__main__":
    build_all(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CITY)
