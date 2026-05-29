"""Подключаемый fallback на коммерческие геокодеры (2ГИС / Yandex).

Используются, только если заданы ключи в окружении, и только как запасной
вариант, когда локальный OSM-результат не найден / низкой уверенности.
По умолчанию провайдер отсутствует (offline-режим).

Env:
  NUKTE_PROVIDER = twogis | yandex
  NUKTE_2GIS_KEY = ...
  NUKTE_YANDEX_KEY = ...
"""
import os
from typing import Optional

import requests

from .cities import get_city, DEFAULT_CITY


class Provider:
    name = "base"

    def geocode(self, query: str, city: str = DEFAULT_CITY) -> Optional[dict]:
        raise NotImplementedError


class YandexProvider(Provider):
    name = "yandex"

    def __init__(self, key: str):
        self.key = key

    def geocode(self, query: str, city: str = DEFAULT_CITY) -> Optional[dict]:
        title = get_city(city)["title"]
        try:
            r = requests.get(
                "https://geocode-maps.yandex.ru/1.x/",
                params={"apikey": self.key, "format": "json",
                        "geocode": f"{title}, {query}"},
                timeout=10,
            )
            r.raise_for_status()
            members = (r.json()["response"]["GeoObjectCollection"]["featureMember"])
            if not members:
                return None
            pos = members[0]["GeoObject"]["Point"]["pos"]  # "lon lat"
            lon, lat = (float(x) for x in pos.split())
            return {"lat": lat, "lon": lon}
        except Exception:  # noqa: BLE001
            return None


class TwoGisProvider(Provider):
    name = "twogis"

    def __init__(self, key: str):
        self.key = key

    def geocode(self, query: str, city: str = DEFAULT_CITY) -> Optional[dict]:
        title = get_city(city)["title"]
        try:
            r = requests.get(
                "https://catalog.api.2gis.com/3.0/items/geocode",
                params={"q": f"{title}, {query}", "fields": "items.point",
                        "key": self.key},
                timeout=10,
            )
            r.raise_for_status()
            items = r.json().get("result", {}).get("items", [])
            if not items or "point" not in items[0]:
                return None
            pt = items[0]["point"]
            return {"lat": pt["lat"], "lon": pt["lon"]}
        except Exception:  # noqa: BLE001
            return None


def get_provider() -> Optional[Provider]:
    """Вернуть сконфигурированный провайдер или None (если ключей нет)."""
    which = os.environ.get("NUKTE_PROVIDER", "").lower()
    if which == "yandex" and os.environ.get("NUKTE_YANDEX_KEY"):
        return YandexProvider(os.environ["NUKTE_YANDEX_KEY"])
    if which == "twogis" and os.environ.get("NUKTE_2GIS_KEY"):
        return TwoGisProvider(os.environ["NUKTE_2GIS_KEY"])
    return None
