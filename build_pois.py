"""Построение индекса POI из GeoJSON-слепка.

Результат (pickle): список словарей
  {name, kind, lat, lon, latin}  где latin — латинский ключ из всех имён POI.
"""
import json
import pickle

import config
from translit import to_latin_key

POI_GEOJSON = config.DATA_DIR / "almaty_pois.geojson"
POI_INDEX = config.DATA_DIR / "poi_index.pkl"


def main():
    if not POI_GEOJSON.exists():
        raise SystemExit(f"Нет {POI_GEOJSON}. Сначала запусти download_pois.py")
    with open(POI_GEOJSON, encoding="utf-8") as f:
        fc = json.load(f)

    pois = []
    for feat in fc["features"]:
        p = feat["properties"]
        names = [p.get(k) for k in ("name", "name:ru", "name:kk", "name:en", "brand")]
        names = [n for n in names if n]
        if not names:
            continue
        latin = " | ".join(to_latin_key(n) for n in names)
        lon, lat = feat["geometry"]["coordinates"]
        pois.append({
            "name": names[0],
            "kind": p.get("kind", "poi"),
            "lat": lat,
            "lon": lon,
            "latin": latin,
        })

    with open(POI_INDEX, "wb") as f:
        pickle.dump(pois, f)
    print(f"[pois] проиндексировано {len(pois)} POI -> {POI_INDEX}")


if __name__ == "__main__":
    main()
