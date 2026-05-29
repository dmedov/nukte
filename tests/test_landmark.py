"""Тесты «улица + место» (нужны данные POI)."""
from nukte.landmark import geocode_street_place, resolve_place
from markers import needs_pois


@needs_pois
def test_street_near_place_disambiguates():
    # «Мега» в Алматы несколько; улица Макатаева выбирает Mega Park
    r = geocode_street_place("Макатаева", "Мега")
    assert r.found and r.method == "street_near_place"
    assert r.confidence in ("high", "medium")
    assert "mega" in r.note.lower()


@needs_pois
def test_other_mega_for_other_street():
    r = geocode_street_place("Розыбакиева", "Мега")
    assert r.found
    # другая улица -> другая Мега (точки заметно различаются)
    other = geocode_street_place("Макатаева", "Мега")
    from nukte.geocode import haversine_m
    assert haversine_m(r.lon, r.lat, other.lon, other.lat) > 1000


@needs_pois
def test_place_only():
    r = geocode_street_place("", "Dostyk Plaza")
    assert r.found and r.method == "place_only"


@needs_pois
def test_place_not_found():
    r = geocode_street_place("Абая", "НесуществующееМестоZZZ")
    assert not r.found


@needs_pois
def test_alias_resolves():
    cands = resolve_place("Зелёный базар")
    # алиас -> Көк Базар должен попасть в кандидаты
    assert any("базар" in c["name"].lower() or "bazar" in c["name"].lower() for c in cands)
