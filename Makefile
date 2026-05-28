PY := .venv/bin/python

.PHONY: help setup venv data streets pois index test clean clean-data

help:
	@echo "Цели:"
	@echo "  make setup      - окружение + зависимости + данные + индексы (всё с нуля)"
	@echo "  make data       - выкачать данные OSM и построить индексы"
	@echo "  make streets    - только улицы (download + build)"
	@echo "  make pois       - только места (download + build)"
	@echo "  make test       - дымовой прогон eval_pairs.py"
	@echo "  make clean      - удалить venv и кэш"
	@echo "  make clean-data - удалить выкачанные данные и индексы"

setup:
	./setup.sh

venv:
	python3 -m venv .venv
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r requirements.txt

streets:
	$(PY) download.py
	$(PY) build_index.py

pois:
	$(PY) download_pois.py
	$(PY) build_pois.py

data: streets pois

index:
	$(PY) build_index.py
	$(PY) build_pois.py

test:
	$(PY) eval_pairs.py

clean:
	rm -rf .venv **/__pycache__ __pycache__

clean-data:
	rm -f data/*.geojson data/*.pkl
