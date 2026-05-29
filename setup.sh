#!/usr/bin/env bash
# Инициализация «с нуля»: окружение + пакет + данные OSM + индексы.
# Использование:  ./setup.sh [city]   (по умолчанию almaty)
set -euo pipefail
cd "$(dirname "$0")"

CITY="${1:-almaty}"
VENV=.venv

echo "==> 1/3  Окружение и пакет"
[ -d "$VENV" ] || python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet -e ".[dev]"

echo "==> 2/3  Выгрузка данных OSM ($CITY)"
"$VENV/bin/python" -m nukte.data_fetch "$CITY"

echo "==> 3/3  Построение индексов"
"$VENV/bin/python" -m nukte.build "$CITY"

echo
echo "Готово. Примеры:"
echo "  $VENV/bin/nukte locate \"на углу Абая и Розыбакиева\""
echo "  $VENV/bin/nukte place \"Макатаева\" \"Мега\""
echo "  $VENV/bin/pytest -q"
