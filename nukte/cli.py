"""CLI nukte.

  nukte locate "на углу Абая и Розыбакиева"
  nukte intersect "Абая" "Достык"
  nukte place "Макатаева" "Мега"
  nukte mkr "Аксай-3" --house 5
  nukte fetch [city]        # выгрузить данные OSM
  nukte build [city]        # построить индексы
"""
import argparse
import json

from .cities import DEFAULT_CITY
from .geocode import geocode
from .landmark import geocode_street_place
from .microdistrict import geocode_microdistrict
from .locate import locate


def _print(res, as_json: bool):
    if as_json:
        print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
        return
    if not res.found:
        print(f"✗ {res.note}")
        return
    print(f"✓ {res.lat:.6f}, {res.lon:.6f}   [{res.confidence}] ({res.method}) "
          f"src={res.source}")
    if res.note:
        print(f"  {res.note}")
    print(f"  карта: https://www.openstreetmap.org/?mlat={res.lat:.6f}"
          f"&mlon={res.lon:.6f}#map=18/{res.lat:.6f}/{res.lon:.6f}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="nukte", description="Геокодер по тексту/улицам")
    ap.add_argument("--city", default=DEFAULT_CITY)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--provider", action="store_true",
                    help="разрешить fallback на коммерческий геокодер (нужны ключи в env)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("locate", help="разобрать свободный текст и геокодировать")
    p.add_argument("text")
    p = sub.add_parser("intersect", help="пересечение двух улиц")
    p.add_argument("a"); p.add_argument("b")
    p = sub.add_parser("place", help="улица + место")
    p.add_argument("street"); p.add_argument("place")
    p = sub.add_parser("mkr", help="микрорайон (+ дом)")
    p.add_argument("name"); p.add_argument("--house", default=None)
    p = sub.add_parser("fetch", help="выгрузить данные OSM")
    p = sub.add_parser("build", help="построить индексы")

    args = ap.parse_args(argv)

    if args.cmd == "fetch":
        from .data_fetch import fetch_all
        fetch_all(args.city)
        return
    if args.cmd == "build":
        from .build import build_all
        build_all(args.city)
        return

    if args.cmd == "locate":
        res = locate(args.text, city=args.city, use_provider=args.provider)
    elif args.cmd == "intersect":
        res = geocode(args.a, args.b, args.city)
    elif args.cmd == "place":
        res = geocode_street_place(args.street, args.place, args.city)
    elif args.cmd == "mkr":
        res = geocode_microdistrict(args.name, args.house, args.city)
    else:  # pragma: no cover
        ap.error("unknown command")
    _print(res, args.json)


if __name__ == "__main__":
    main()
