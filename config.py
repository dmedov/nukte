"""Глобальная конфигурация геокодера пересечений (Алматы, B1: локальный OSM)."""
from pathlib import Path

# --- Пути ---
ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RAW_GEOJSON = DATA_DIR / "almaty_streets.geojson"   # локальный «слепок» OSM
INDEX_FILE = DATA_DIR / "street_index.pkl"          # построенный локальный индекс

# --- Bounding box Алматы (south, west, north, east) ---
# Захватываем город с запасом + пригороды.
ALMATY_BBOX = (43.10, 76.75, 43.40, 77.10)

# --- Overpass (источник для одноразовой выгрузки в локальный файл) ---
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
]

# Какие highway считаем «улицами» (named ways этих типов).
HIGHWAY_TYPES = [
    "motorway", "motorway_link", "trunk", "trunk_link",
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "residential", "unclassified",
    "living_street", "road", "pedestrian", "service",
]

# --- Параметры матчинга ---
FUZZY_THRESHOLD = 82      # минимальный score rapidfuzz для принятия fuzzy-совпадения
FUZZY_TOPK = 5            # сколько кандидатов возвращать
DATELINE = None
