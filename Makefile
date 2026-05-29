PY := .venv/bin/python
CITY ?= almaty

.PHONY: help setup venv data fetch build test lint clean clean-data

help:
	@echo "Цели (CITY=$(CITY)):"
	@echo "  make setup      - окружение + пакет + данные + индексы (всё с нуля)"
	@echo "  make data       - fetch + build"
	@echo "  make fetch      - выкачать данные OSM"
	@echo "  make build      - построить индексы"
	@echo "  make test       - pytest"
	@echo "  make clean      - удалить venv и кэш"
	@echo "  make clean-data - удалить выкачанные данные и индексы"

setup:
	./setup.sh $(CITY)

venv:
	python3 -m venv .venv
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -e ".[dev]"

fetch:
	$(PY) -m nukte.data_fetch $(CITY)

build:
	$(PY) -m nukte.build $(CITY)

data: fetch build

test:
	$(PY) -m pytest -q

clean:
	rm -rf .venv .pytest_cache **/__pycache__ __pycache__ *.egg-info

clean-data:
	rm -f data/*.geojson data/*.pkl
