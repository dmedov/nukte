"""Конфигурация и пути (многогородовые)."""
from pathlib import Path

from .cities import DEFAULT_CITY

PKG_DIR = Path(__file__).resolve().parent
ROOT = PKG_DIR.parent
DATA_DIR = ROOT / "data"

# --- Overpass (источник одноразовой выгрузки в локальные файлы) ---
OVERPASS_ENDPOINTS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
]

# Какие highway считаем «улицами».
HIGHWAY_TYPES = [
    "motorway", "motorway_link", "trunk", "trunk_link",
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "residential", "unclassified",
    "living_street", "road", "pedestrian", "service",
]

# --- Параметры матчинга ---
FUZZY_THRESHOLD = 82
FUZZY_TOPK = 5
PLACE_FUZZY_THRESHOLD = 80
CLUSTER_RADIUS_M = 300.0
NEAR_STREET_HIGH_M = 200
NEAR_STREET_OK_M = 600


# --- Пути к данным по городу ---
def _p(city: str, suffix: str) -> Path:
    return DATA_DIR / f"{(city or DEFAULT_CITY).lower()}_{suffix}"


def streets_geojson(city=DEFAULT_CITY): return _p(city, "streets.geojson")
def street_index(city=DEFAULT_CITY): return _p(city, "street_index.pkl")
def pois_geojson(city=DEFAULT_CITY): return _p(city, "pois.geojson")
def poi_index(city=DEFAULT_CITY): return _p(city, "poi_index.pkl")
def places_geojson(city=DEFAULT_CITY): return _p(city, "places.geojson")
def places_index(city=DEFAULT_CITY): return _p(city, "places_index.pkl")
def renames_file(city=DEFAULT_CITY): return _p(city, "renames.json")
def aliases_file(city=DEFAULT_CITY): return _p(city, "places_aliases.json")
