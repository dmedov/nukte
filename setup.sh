#!/usr/bin/env bash
# Инициализация проекта «с нуля»: окружение + зависимости + данные + индексы.
# Использование:  ./setup.sh
set -euo pipefail

cd "$(dirname "$0")"

PY=python3
VENV=.venv

echo "==> 1/4  Виртуальное окружение"
if [ ! -d "$VENV" ]; then
  "$PY" -m venv "$VENV"
fi
# shellcheck disable=SC1091
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet -r requirements.txt

echo "==> 2/4  Загрузка улиц из OpenStreetMap"
"$VENV/bin/python" download.py

echo "==> 3/4  Загрузка POI (мест) из OpenStreetMap"
"$VENV/bin/python" download_pois.py

echo "==> 4/4  Построение индексов"
"$VENV/bin/python" build_index.py
"$VENV/bin/python" build_pois.py

echo
echo "Готово. Примеры:"
echo "  $VENV/bin/python cli.py \"Абая\" \"Достык\""
echo "  $VENV/bin/python place_cli.py \"Макатаева\" \"Мега\""
