"""Нормализация и каноникализация названий улиц.

Приводит «грязное» название из текста и имя из OSM к одному ключу:
типы объектов, двуязычие RU/KK, казахские буквы, переименования (per city).
"""
import json
import re
import unicodedata

from . import config
from .cities import DEFAULT_CITY

TYPE_TOKENS = {
    # RU
    "улица", "ул", "проспект", "пр", "прт", "пркт", "переулок", "пер",
    "бульвар", "бул", "шоссе", "ш", "микрорайон", "мкр", "мкрн", "мрн",
    "тупик", "проезд", "площадь", "пл", "набережная", "наб", "аллея",
    "квартал", "кв", "жилмассив", "жм", "разъезд", "станция", "тракт",
    # KK
    "көше", "коше", "даңғылы", "дангылы", "даңғыл", "дангыл", "ауданы",
    "шағын", "шагын", "ауданшасы", "алаңы", "аланы", "тұйық", "туйык",
    # служебные
    "имени", "им", "the", "of",
}

KK_MAP = str.maketrans({
    "ә": "а", "ғ": "г", "қ": "к", "ң": "н", "ө": "о", "ұ": "у",
    "ү": "у", "һ": "х", "і": "и", "ё": "е",
    "Ә": "а", "Ғ": "г", "Қ": "к", "Ң": "н", "Ө": "о", "Ұ": "у",
    "Ү": "у", "Һ": "х", "І": "и", "Ё": "е",
})


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFC", s))


def normalize_name(name: str) -> str:
    """Базовая нормализация: регистр, KK-буквы, срезание типов, пунктуация."""
    if not name:
        return ""
    s = _strip_accents(name).lower().strip()
    s = s.translate(KK_MAP)
    s = re.sub(r"[.\-_/\\]", " ", s)
    s = re.sub(r"[^\w\s]", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip()
    if not s:
        return ""
    tokens = [t for t in s.split(" ") if t and t not in TYPE_TOKENS]
    return " ".join(tokens).strip()


# --- Карта переименований (кэш по городу) ---
_RENAMES_CACHE = {}


def _build_renames(city: str) -> dict:
    f = config.renames_file(city)
    if not f.exists():
        return {}
    with open(f, encoding="utf-8") as fh:
        raw_src = json.load(fh).get("renames", {})
    raw = {normalize_name(k): normalize_name(v) for k, v in raw_src.items()}
    raw = {k: v for k, v in raw.items() if k and v and k != v}
    new_names = set(raw.values())
    # не перенаправляем имя, которое само является действующей улицей
    return {k: v for k, v in raw.items() if k not in new_names}


def get_renames(city: str = DEFAULT_CITY) -> dict:
    city = (city or DEFAULT_CITY).lower()
    if city not in _RENAMES_CACHE:
        _RENAMES_CACHE[city] = _build_renames(city)
    return _RENAMES_CACHE[city]


def canonical_name(name: str, city: str = DEFAULT_CITY) -> str:
    """Нормализация + применение карты переименований (старое -> новое)."""
    n = normalize_name(name)
    return get_renames(city).get(n, n)
