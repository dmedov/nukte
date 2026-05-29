"""Тесты единого маршрутизатора locate()."""
from nukte.locate import locate
from markers import needs_streets, needs_pois


def test_empty_query():
    r = locate("")
    assert not r.found and "пуст" in r.note.lower()


def test_unknown_text_routes_to_not_found():
    r = locate("совершенно не про адрес")
    assert not r.found


@needs_streets
def test_explicit_intersection():
    r = locate(street_a="Абая", street_b="Розыбакиева")
    assert r.found


@needs_streets
def test_text_intersection():
    r = locate("на углу Абая и Розыбакиева")
    assert r.found
    assert r.street_b.get("parsed", {}).get("type") == "intersection"


@needs_pois
def test_text_street_place():
    r = locate("на Макатаева возле Меги")
    assert r.found and r.method == "street_near_place"
