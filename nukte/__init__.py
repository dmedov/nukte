"""nukte — геокодер по текстовому описанию места.

Две улицы, «улица + место» или «мкр + дом» -> координата. На данных
OpenStreetMap. Сейчас город по умолчанию — Алматы, архитектура многогородовая.
"""
from .geocode import geocode, GeocodeResult, resolve_street
from .landmark import geocode_street_place, resolve_place
from .microdistrict import geocode_microdistrict, resolve_microdistrict
from .extract import extract
from .locate import locate

__all__ = [
    "geocode",
    "geocode_street_place",
    "geocode_microdistrict",
    "resolve_street",
    "resolve_place",
    "resolve_microdistrict",
    "extract",
    "locate",
    "GeocodeResult",
]

__version__ = "0.1.0"
