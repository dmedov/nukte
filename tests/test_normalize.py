"""Unit-тесты нормализации и переименований (без данных индекса)."""
from nukte.normalize import normalize_name, canonical_name, get_renames


def test_strip_type_tokens():
    assert normalize_name("проспект Абая") == "абая"
    assert normalize_name("улица Сейфуллина") == "сейфуллина"
    assert normalize_name("мкр Самал") == "самал"


def test_kazakh_letters():
    assert normalize_name("Төле би") == "толе би"
    assert normalize_name("Абай даңғылы") == "абай"
    assert normalize_name("Жібек жолы") == "жибек жолы"


def test_yo_and_punct():
    assert normalize_name("Жёлтоксан") == normalize_name("Желтоксан")
    assert normalize_name("Розы-Люксембург") == "розы люксембург"


def test_renames_applied():
    assert canonical_name("Фурманова") == "назарбаева"
    assert canonical_name("Дзержинского") == "наурызбай батыра"
    assert canonical_name("Карла Маркса") == "кунаева"
    assert canonical_name("Розы Люксембург") == "кулымбетова"
    assert canonical_name("Ленина") == "достык"


def test_rename_collision_guard():
    # действующие улицы НЕ должны перенаправляться на чужие имена
    renames = get_renames()
    for current in ("гагарина", "майлина", "зенкова", "алтынсарина"):
        assert current not in renames


def test_no_rename_is_identity():
    assert canonical_name("Сатпаева") == "сатпаева"


def test_empty():
    assert normalize_name("") == ""
    assert canonical_name("   ") == ""
