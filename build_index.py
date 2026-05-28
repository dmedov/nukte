"""Построение локального индекса улиц из GeoJSON-слепка OSM.

Результат (pickle):
  index   : { canonical_name -> [LineString, ...] }   геометрии всех участков
  display : { canonical_name -> set(оригинальные названия) }
  keys    : [canonical_name, ...]                      для fuzzy-поиска
"""
import json
import pickle
from collections import defaultdict

from shapely.geometry import LineString

import config
from normalize import canonical_name


def main():
    if not config.RAW_GEOJSON.exists():
        raise SystemExit(f"Нет файла {config.RAW_GEOJSON}. Сначала запусти download.py")

    with open(config.RAW_GEOJSON, encoding="utf-8") as f:
        fc = json.load(f)

    index = defaultdict(list)
    display = defaultdict(set)
    skipped = 0

    for feat in fc["features"]:
        coords = feat["geometry"]["coordinates"]
        if not coords or len(coords) < 2:
            skipped += 1
            continue
        try:
            line = LineString(coords)
        except Exception:  # noqa: BLE001
            skipped += 1
            continue

        props = feat["properties"]
        # Индексируем под всеми доступными вариантами имени (name / ru / kk).
        names = {props.get(k) for k in ("name", "name:ru", "name:kk")}
        names.discard(None)
        keys_for_this = set()
        for nm in names:
            key = canonical_name(nm)
            if key:
                keys_for_this.add(key)
                display[key].add(nm)
        for key in keys_for_this:
            index[key].append(line)

    index = dict(index)
    display = {k: sorted(v) for k, v in display.items()}
    keys = sorted(index.keys())

    payload = {"index": index, "display": display, "keys": keys}
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(config.INDEX_FILE, "wb") as f:
        pickle.dump(payload, f)

    total_segments = sum(len(v) for v in index.values())
    print(f"[build] уникальных улиц: {len(keys)}")
    print(f"[build] всего участков:  {total_segments}")
    print(f"[build] пропущено:       {skipped}")
    print(f"[build] индекс -> {config.INDEX_FILE}")


if __name__ == "__main__":
    main()
