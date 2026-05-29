"""Извлечение структуры локации из свободного текста (модуль A, офлайн).

Разбирает фразы вида:
  «на углу Абая и Розыбакиева»      -> intersection
  «на Макатаева возле Меги»          -> street_place
  «мкр Аксай-3 дом 5»                -> microdistrict

Это прагматичный rule-based парсер (без сети). Для сложных постов
предусмотрен хук extract_with_llm() — подключается отдельно при наличии LLM.
ВНИМАНИЕ: качество rule-based извлечения ограничено; см. README.
"""
import re

# Маркеры пересечения (длинные — раньше коротких, важно для вырезания)
_INTERSECTION_MARKERS = ["на пересечении", "на углу", "пересечение", "пересеч",
                         "перекрёстке", "перекрёст", "перекрест", "углу", "угол",
                         "уг."]
# Предлоги «улица + место»
_PLACE_PREPS = ["возле", "около", "рядом с", "рядом", "напротив", "в районе",
                "за ", "перед ", "у "]
# Разделители двух улиц
_SEP_RE = re.compile(r"\s*(?:/|—|–|\bи\b|\bх\b)\s*", re.IGNORECASE)
# Лид-предлоги/типы перед названием улицы
_STREET_LEADS = ["на улице", "по улице", "на проспекте", "улица", "улице", "ул.",
                 "проспект", "пр.", "на", "по", "в"]
# Слова-«хвосты», на которых обрезаем название места
_STOP = {"помогите", "пожалуйста", "вознаграждение", "сегодня", "вчера", "ночью",
         "потерялся", "потерялась", "потеряли", "пропал", "пропала", "нашёлся",
         "нашлась", "нашли", "район", "примерно", "где", "это"}

_MKR_RE = re.compile(
    r"(?:микрорайон\w*|мкрн?|м-?н)\.?\s+"
    r"(?P<name>\w+(?:[-\s]?\d+)?)"
    r"(?:[\s,]*(?:дом|д)\.?\s*(?P<house>\d+[а-яА-Я]?))?",
    re.IGNORECASE,
)


def _clean(s: str) -> str:
    s = re.sub(r"[^\w\s/—–.-]", " ", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip(" ,.-")


def _street_from_left(left: str) -> str:
    """Из левой части («...на макатаева») вытащить название улицы."""
    s = left.strip()
    low = s.lower()
    cut = 0
    for lead in _STREET_LEADS:
        for m in re.finditer(r"(?:^|\s)" + re.escape(lead) + r"(?=\s)", low):
            cut = max(cut, m.end())
    toks = _clean(s[cut:]).split()
    if not toks:
        return ""
    return " ".join(toks[-2:]) if len(toks) >= 2 and len(toks[-1]) <= 3 else toks[-1]


def _trim_place(s: str) -> str:
    toks = []
    for t in _clean(s).split():
        if t.lower() in _STOP:
            break
        toks.append(t)
        if len(toks) >= 3:
            break
    return " ".join(toks)


def _split_two_streets(text: str):
    t = text
    for m in _INTERSECTION_MARKERS:
        t = re.sub(re.escape(m), " ", t, flags=re.IGNORECASE)
    parts = [_clean(p) for p in _SEP_RE.split(t) if _clean(p)]
    parts = [p for p in parts if p]
    if len(parts) >= 2:
        a = " ".join(parts[0].split()[-2:])
        b = " ".join(parts[1].split()[:2])
        return a, b
    return None


def extract(text: str, city: str = None) -> dict:
    """Текст -> {type, ...поля, raw}. type: intersection/street_place/microdistrict/unknown."""
    raw = text or ""
    low = raw.lower()

    # 1) микрорайон (+ дом)
    m = _MKR_RE.search(raw)
    if m:
        return {"type": "microdistrict", "mkr": m.group("name").strip(" ,.-"),
                "house": m.group("house"), "raw": raw}

    # 2) улица + место
    for prep in _PLACE_PREPS:
        idx = low.find(" " + prep) if not low.startswith(prep) else 0
        if idx != -1:
            left = raw[:idx]
            right = raw[idx + len(prep) + (0 if idx == 0 else 1):]
            place = _trim_place(right)
            if place:
                return {"type": "street_place",
                        "street": _street_from_left(left), "place": place, "raw": raw}

    # 3) пересечение
    has_marker = any(mk in low for mk in _INTERSECTION_MARKERS) or _SEP_RE.search(raw)
    if has_marker:
        pair = _split_two_streets(raw)
        if pair and pair[0] and pair[1]:
            return {"type": "intersection", "street_a": pair[0],
                    "street_b": pair[1], "raw": raw}

    return {"type": "unknown", "raw": raw}


def extract_with_llm(text: str, city: str = None):  # pragma: no cover
    """Хук для LLM-извлечения. Не реализован (нет LLM в офлайн-сборке).

    Должен возвращать тот же формат, что extract(). Подключи свою модель здесь.
    """
    raise NotImplementedError("LLM-экстракция не подключена; используйте extract().")
