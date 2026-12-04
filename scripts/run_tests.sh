#!/usr/bin/env bash
# Запуск тестов и генерация Allure-отчёта в Linux/macOS.
set -euo pipefail

cd "$(dirname "$0")/.."

PYTHON="${PYTHON:-python3}"
if [[ -x ".venv/bin/python" ]]; then
  PYTHON=".venv/bin/python"
fi

"$PYTHON" -m pytest "$@"

if command -v allure >/dev/null 2>&1; then
  allure generate allure-results -o allure-report --clean
  echo "Allure report: allure-report/index.html"
else
  echo "Allure CLI не найден; результаты лежат в allure-results/" >&2
fi
