"""Тесты пересечений (нужны данные индекса улиц)."""
from nukte.geocode import geocode, resolve_street, haversine_m
from markers import needs_streets


@needs_streets
def test_basic_intersection():
    r = geocode("Сатпаева", "Жарокова")
    assert r.found and r.method == "intersection"
    assert r.confidence in ("high", "medium")
    assert 43.0 < r.lat < 43.45 and 76.7 < r.lon < 77.1


@needs_streets
def test_rename_same_point():
    a = geocode("Фурманова", "Абая")
    b = geocode("Назарбаева", "Абая")
    assert a.found and b.found
    assert haversine_m(a.lon, a.lat, b.lon, b.lat) < 5


@needs_streets
def test_ambiguous_same_name_streets():
    r = geocode("Абая", "Достык")
    assert r.found
    # несколько «Достык» -> неоднозначность, но точка валидная
    assert r.method in ("intersection", "intersection_ambiguous")


@needs_streets
def test_short_vs_full_name():
    # «Макатаева» должна находить «Мукагали Макатаева»
    sm = resolve_street("Макатаева")
    assert sm.found
    assert any("мукагали" in k for k in sm.matched_keys)


@needs_streets
def test_latin_input_fallback():
    sm = resolve_street("Dostyk")
    assert sm.found


@needs_streets
def test_typo_fuzzy():
    r = geocode("Сейфулина", "Толе би")  # одна «л»
    assert r.found


@needs_streets
def test_street_not_found():
    r = geocode("Абая", "ОченьСтраннаяУлицаХХХ")
    assert not r.found
    assert "не найден" in r.note.lower()
