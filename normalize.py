"""Нормализация и каноникализация названий улиц Алматы.

Ключевая задача: привести «грязное» название из поста и название из OSM
к одному ключу. Учитываем:
  - типы объектов (улица/проспект/мкр/көше/даңғылы...),
  - двуязычие RU/KK и казахские буквы,
  - устаревшие/переименованные названия (старое -> новое).
"""
import json
import re
import unicodedata
from pathlib import Path

# Токены-типы объектов, которые срезаем из названия.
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

# Карта казахских/спорных букв -> упрощённый кириллический вид (для ключа матчинга).
KK_MAP = str.maketrans({
    "ә": "а", "ғ": "г", "қ": "к", "ң": "н", "ө": "о", "ұ": "у",
    "ү": "у", "һ": "х", "і": "и", "ё": "е",
    "Ә": "а", "Ғ": "г", "Қ": "к", "Ң": "н", "Ө": "о", "Ұ": "у",
    "Ү": "у", "Һ": "х", "І": "и", "Ё": "е",
})

# Переименования улиц грузим из проверенного data-файла (старое -> новое).
# Источник и оговорки см. в data/almaty_renames.json.
_RENAMES_FILE = Path(__file__).resolve().parent / "data" / "almaty_renames.json"


def _load_renames_raw() -> dict:
    if not _RENAMES_FILE.exists():
        return {}
    with open(_RENAMES_FILE, encoding="utf-8") as f:
        return json.load(f).get("renames", {})


def _strip_accents(s: str) -> str:
    # Сохраняем кириллицу, убираем комбинируемые диакритики (на всякий случай).
    return "".join(c for c in unicodedata.normalize("NFC", s))


def normalize_name(name: str) -> str:
    """Базовая нормализация: регистр, KK-буквы, срезание типов, пунктуация."""
    if not name:
        return ""
    s = _strip_accents(name).lower().strip()
    s = s.translate(KK_MAP)
    # дефисы и точки -> пробел, прочую пунктуацию убираем
    s = re.sub(r"[.\-_/\\]", " ", s)
    s = re.sub(r"[^\w\s]", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip()
    if not s:
        return ""
    tokens = [t for t in s.split(" ") if t and t not in TYPE_TOKENS]
    return " ".join(tokens).strip()


def _build_renames() -> dict:
    """Нормализуем карту переименований и защищаемся от коллизий.

    Если старое название совпадает с каким-либо действующим (новым) именем,
    исключаем такую запись, чтобы не перенаправлять действующую улицу.
    """
    raw = {normalize_name(k): normalize_name(v) for k, v in _load_renames_raw().items()}
    raw = {k: v for k, v in raw.items() if k and v and k != v}
    new_names = set(raw.values())
    return {k: v for k, v in raw.items() if k not in new_names}


# Карта переименований: нормализованное СТАРОЕ -> нормализованное НОВОЕ.
RENAMES = _build_renames()


def canonical_name(name: str) -> str:
    """Нормализация + применение карты переименований (старое -> новое)."""
    n = normalize_name(name)
    return RENAMES.get(n, n)
