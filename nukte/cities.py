"""Реестр городов. Добавление города = одна запись здесь + выгрузка данных.

bbox в порядке (south, west, north, east) — как в Overpass.
"""

CITIES = {
    "almaty": {
        "title": "Алматы",
        "bbox": (43.10, 76.75, 43.40, 77.10),
        "country": "KZ",
    },
    # Заготовки на будущее (раскомментировать + выгрузить данные):
    # "astana": {"title": "Астана", "bbox": (51.00, 71.20, 51.30, 71.70), "country": "KZ"},
    # "shymkent": {"title": "Шымкент", "bbox": (42.25, 69.45, 42.45, 69.75), "country": "KZ"},
}

DEFAULT_CITY = "almaty"


def get_city(city: str) -> dict:
    city = (city or DEFAULT_CITY).lower()
    if city not in CITIES:
        raise KeyError(f"Город '{city}' не зарегистрирован. Доступны: {', '.join(CITIES)}")
    return CITIES[city]
