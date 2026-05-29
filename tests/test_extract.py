"""Unit-тесты извлечения структуры из текста (без данных)."""
from nukte.extract import extract


def test_intersection_ugol_i():
    r = extract("потерялся кот на углу Абая и Розыбакиева")
    assert r["type"] == "intersection"
    assert "абая" in r["street_a"].lower()
    assert "розыбакиева" in r["street_b"].lower()


def test_intersection_slash():
    r = extract("Толе би / Сейфуллина")
    assert r["type"] == "intersection"
    assert "толе" in r["street_a"].lower()
    assert "сейфуллина" in r["street_b"].lower()


def test_street_place():
    r = extract("видели собаку на Макатаева возле Меги")
    assert r["type"] == "street_place"
    assert "макатаева" in r["street"].lower()
    assert "мег" in r["place"].lower()


def test_microdistrict_with_house():
    r = extract("мкр Аксай-3 дом 5")
    assert r["type"] == "microdistrict"
    assert "аксай" in r["mkr"].lower()
    assert r["house"] == "5"


def test_microdistrict_no_house():
    r = extract("где-то в микрорайоне Самал")
    assert r["type"] == "microdistrict"
    assert "самал" in r["mkr"].lower()


def test_unknown():
    assert extract("просто текст без адреса")["type"] == "unknown"
    assert extract("")["type"] == "unknown"
