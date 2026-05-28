"""CLI: две улицы -> координата пересечения (Алматы).

Примеры:
  python cli.py "Абая" "Достык"
  python cli.py "Толе би" "Сейфуллина" --json
"""
import argparse
import json

from geocode import geocode


def main():
    ap = argparse.ArgumentParser(description="Геокодер пересечений улиц Алматы (B1, локальный OSM)")
    ap.add_argument("street_a", help="Первая улица")
    ap.add_argument("street_b", help="Вторая улица")
    ap.add_argument("--json", action="store_true", help="Вывести полный JSON-результат")
    args = ap.parse_args()

    res = geocode(args.street_a, args.street_b)

    if args.json:
        print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
        return

    if not res.found:
        print(f"✗ {res.note}")
        sa, sb = res.street_a, res.street_b
        for label, sm in (("A", sa), ("B", sb)):
            if not sm["found"] and sm["alternatives"]:
                print(f"  похожие на {label} ('{sm['query']}'): {', '.join(sm['alternatives'][:3])}")
        return

    print(f"✓ {res.lat:.6f}, {res.lon:.6f}   [{res.confidence}] ({res.method})")
    a = res.street_a["best_display"] or res.street_a["canonical"]
    b = res.street_b["best_display"] or res.street_b["canonical"]
    print(f"  улицы: {a} × {b}")
    if res.street_a["score"] < 100 or res.street_b["score"] < 100:
        print(f"  fuzzy-матчинг: A={res.street_a['score']:.0f}, B={res.street_b['score']:.0f}")
    if res.note:
        print(f"  прим.: {res.note}")
    if len(res.candidates) > 1:
        print(f"  кандидатов: {len(res.candidates)}")
    print(f"  карта: https://www.openstreetmap.org/?mlat={res.lat:.6f}&mlon={res.lon:.6f}#map=18/{res.lat:.6f}/{res.lon:.6f}")


if __name__ == "__main__":
    main()
