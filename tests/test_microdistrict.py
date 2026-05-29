"""Тесты микрорайонов (нужны данные places; иначе пропуск)."""
from nukte.microdistrict import geocode_microdistrict, resolve_microdistrict
from markers import needs_places


@needs_places
def test_resolve_some_microdistrict():
    # хотя бы один известный мкр Алматы должен находиться
    found_any = False
    for name in ("Самал", "Аксай", "Орбита", "Коктем", "Алмагуль"):
        if resolve_microdistrict(name):
            found_any = True
            break
    assert found_any


@needs_places
def test_geocode_microdistrict_point():
    cands = resolve_microdistrict("Самал") or resolve_microdistrict("Аксай")
    if not cands:
        return
    name = cands[0]["name"]
    r = geocode_microdistrict(name)
    assert r.found and r.method == "microdistrict"
    assert 43.0 < r.lat < 43.45


def test_missing_data_graceful():
    # без данных не падает, а честно сообщает «не найден»
    r = geocode_microdistrict("ВымышленныйМикрорайонZZZ")
    assert not r.found
