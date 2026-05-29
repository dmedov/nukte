"""Регрессионный golden-set с допуском по расстоянию.

ВНИМАНИЕ: эталонные координаты здесь — self-derived (получены этим же
геокодером и сверены глазами по карте), а НЕ из независимого источника.
Назначение теста — ловить РЕГРЕССИИ, а не доказывать абсолютную точность.
Для настоящих метрик нужен внешний эталон (2ГИС/Yandex) — см. README.
"""
from nukte.geocode import geocode, haversine_m
from nukte.landmark import geocode_street_place
from markers import needs_streets, needs_pois

TOL_M = 400

GOLDEN_INTERSECTIONS = [
    ("Сатпаева", "Жарокова", 43.235225, 76.899917),
    ("Гоголя", "Кунаева", 43.260275, 76.949551),
    ("Райымбека", "Сейфуллина", 43.269374, 76.930868),
    ("Толе би", "Сейфуллина", 43.254007, 76.932865),
    ("Абая", "Розыбакиева", 43.238550, 76.889754),
]


@needs_streets
def test_golden_intersections():
    bad = []
    for a, b, lat, lon in GOLDEN_INTERSECTIONS:
        r = geocode(a, b)
        if not r.found or haversine_m(r.lon, r.lat, lon, lat) > TOL_M:
            d = haversine_m(r.lon, r.lat, lon, lat) if r.found else float("inf")
            bad.append(f"{a}×{b}: {d:.0f}m")
    assert not bad, f"вне допуска {TOL_M}м: {bad}"


@needs_pois
def test_golden_street_place():
    r = geocode_street_place("Макатаева", "Мега")
    assert r.found
    assert haversine_m(r.lon, r.lat, 76.929381, 43.262879) < TOL_M
