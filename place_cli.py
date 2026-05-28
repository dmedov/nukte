"""CLI: улица + популярное место -> координата (Алматы).

Примеры:
  python place_cli.py "Макатаева" "Мега"      # точка на Макатаева возле Меги
  python place_cli.py "" "Dostyk Plaza"       # только место
  python place_cli.py "Аль-Фараби" "Есентай" --json
"""
import argparse
import json

from landmark import geocode_street_place


def main():
    ap = argparse.ArgumentParser(description="Геокодер «улица + место» (Алматы)")
    ap.add_argument("street", help="Улица (можно пустую строку, если только место)")
    ap.add_argument("place", help="Популярное место / ориентир")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    r = geocode_street_place(args.street, args.place)
    if args.json:
        print(json.dumps(r.to_dict(), ensure_ascii=False, indent=2))
        return

    if not r.found:
        print(f"✗ {r.note}")
        cands = (r.street_b or {}).get("candidates", [])
        if cands:
            print("  возможно: " + ", ".join(c["name"] for c in cands[:3]))
        return

    print(f"✓ {r.lat:.6f}, {r.lon:.6f}   [{r.confidence}] ({r.method})")
    if r.note:
        print(f"  {r.note}")
    print(f"  карта: https://www.openstreetmap.org/?mlat={r.lat:.6f}&mlon={r.lon:.6f}#map=18/{r.lat:.6f}/{r.lon:.6f}")


if __name__ == "__main__":
    main()
