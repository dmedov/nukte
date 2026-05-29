"""Unit-тесты транслитерации (без данных)."""
from nukte.translit import to_latin_key


def test_cyrillic_to_latin():
    assert to_latin_key("мега") == "mega"
    assert to_latin_key("Достык") == "dostyk"
    assert to_latin_key("Абая") == "abaya"


def test_kazakh_and_mixed():
    assert to_latin_key("Көк Базар") == "kok bazar"
    assert to_latin_key("MEGA Alma-Ata") == "mega alma ata"


def test_punctuation_collapsed():
    assert to_latin_key("  Dostyk—Plaza! ") == "dostyk plaza"


def test_cross_script_match():
    # запрос на кириллице и латинское имя дают один ключ
    assert to_latin_key("есентай") == to_latin_key("Esentai")


def test_empty():
    assert to_latin_key("") == ""
