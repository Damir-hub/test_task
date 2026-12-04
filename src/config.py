"""Конфигурация тестового проекта.

Все параметры можно переопределить переменными окружения, не меняя код.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

BASE_URL = os.getenv("API_BASE_URL", "http://194.87.126.16").rstrip("/")
DOCS_URL = f"{BASE_URL}/apidocs"
SPEC_URL = f"{BASE_URL}/apispec_1.json"

TIMEOUT = float(os.getenv("API_TIMEOUT", "15"))
POLL_ATTEMPTS = int(os.getenv("API_POLL_ATTEMPTS", "12"))
POLL_INTERVAL = float(os.getenv("API_POLL_INTERVAL", "0.25"))

LOG_DIR = ROOT_DIR / "logs"
ALLURE_RESULTS_DIR = ROOT_DIR / "allure-results"
