"""Единый маршрутизатор: текст ИЛИ явные поля -> координата.

Определяет тип запроса (пересечение / улица+место / микрорайон) и вызывает
соответствующую ветку. Опционально — fallback на коммерческий провайдер,
если локальный результат не найден / низкой уверенности.
"""
from .cities import DEFAULT_CITY
from .geocode import geocode, GeocodeResult
from .landmark import geocode_street_place
from .microdistrict import geocode_microdistrict
from .extract import extract
from .providers import get_provider


def _provider_query(parsed: dict) -> str:
    t = parsed.get("type")
    if t == "intersection":
        return f"{parsed['street_a']} — {parsed['street_b']}"
    if t == "street_place":
        return f"{parsed.get('street','')} {parsed['place']}".strip()
    if t == "microdistrict":
        h = parsed.get("house")
        return f"мкр {parsed['mkr']}" + (f" дом {h}" if h else "")
    return parsed.get("raw", "")


def _dispatch(parsed: dict, city: str) -> GeocodeResult:
    t = parsed.get("type")
    if t == "intersection":
        return geocode(parsed["street_a"], parsed["street_b"], city)
    if t == "street_place":
        return geocode_street_place(parsed.get("street", ""), parsed["place"], city)
    if t == "microdistrict":
        return geocode_microdistrict(parsed["mkr"], parsed.get("house"), city)
    r = GeocodeResult(found=False, city=city)
    r.note = "Не удалось определить тип локации из текста."
    return r


def locate(text: str = None, *, street_a: str = None, street_b: str = None,
           place: str = None, mkr: str = None, house: str = None,
           city: str = DEFAULT_CITY, use_provider: bool = False) -> GeocodeResult:
    city = (city or DEFAULT_CITY).lower()

    # 1) собрать структуру: из явных полей или из текста
    if street_a and street_b:
        parsed = {"type": "intersection", "street_a": street_a, "street_b": street_b}
    elif place:
        parsed = {"type": "street_place", "street": street_a or "", "place": place}
    elif mkr:
        parsed = {"type": "microdistrict", "mkr": mkr, "house": house}
    elif text:
        parsed = extract(text, city)
    else:
        r = GeocodeResult(found=False, city=city)
        r.note = "Пустой запрос."
        return r

    res = _dispatch(parsed, city)
    res.street_b = res.street_b or {}
    if isinstance(res.street_b, dict):
        res.street_b.setdefault("parsed", parsed)

    # 2) fallback на провайдер при необходимости
    if use_provider and (not res.found or res.confidence in ("none", "low")):
        prov = get_provider()
        if prov is not None:
            hit = prov.geocode(_provider_query(parsed), city)
            if hit:
                return GeocodeResult(
                    found=True, lat=hit["lat"], lon=hit["lon"],
                    confidence="medium", method=parsed.get("type", "provider"),
                    city=city, source=f"provider:{prov.name}",
                    note=f"Результат от провайдера {prov.name} (локальный OSM не дал уверенного ответа).",
                )
    return res
