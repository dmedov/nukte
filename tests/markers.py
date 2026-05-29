"""Скип-маркеры для тестов, зависящих от выгруженных данных."""
import pytest
from nukte import config

needs_streets = pytest.mark.skipif(
    not config.street_index().exists(),
    reason="нет индекса улиц (запусти: nukte fetch && nukte build)")
needs_pois = pytest.mark.skipif(
    not config.poi_index().exists(), reason="нет индекса POI")
needs_places = pytest.mark.skipif(
    not config.places_index().exists(), reason="нет индекса микрорайонов")
