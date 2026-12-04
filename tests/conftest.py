"""Общие фикстуры: клиент API, фабрика данных, логи и окружение Allure."""

from __future__ import annotations

import json
import logging
import platform
import re
from datetime import datetime, timezone
from typing import Any

import allure
import pytest

from src import config
from src.api_client import ApiResponse, StudentApi
from src.data import student_payload
from src.utils import is_success, retry_until


def _safe_filename(nodeid: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", nodeid).strip("_")[:180]


@pytest.fixture(scope="session", autouse=True)
def allure_environment() -> None:
    """Добавляет environment.properties и categories.json в allure-results."""

    results_dir = config.ALLURE_RESULTS_DIR
    results_dir.mkdir(parents=True, exist_ok=True)

    properties = {
        "API.Base.URL": config.BASE_URL,
        "API.Docs": config.DOCS_URL,
        "API.Spec": config.SPEC_URL,
        "Test.Framework": "pytest + requests + allure-pytest",
        "Python": platform.python_version(),
        "Platform": platform.platform(),
        "Pytest": pytest.__version__,
        "Run.Started.UTC": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (results_dir / "environment.properties").write_text(
        "\n".join(f"{key}={value}" for key, value in properties.items()) + "\n",
        encoding="utf-8",
    )
    categories = [
        {
            "name": "Дефекты продукта (BUG-*)",
            "matchedStatuses": ["failed"],
            "messageRegex": ".*BUG-.*",
        },
        {
            "name": "Дефекты тестов",
            "matchedStatuses": ["broken"],
        },
    ]
    (results_dir / "categories.json").write_text(
        json.dumps(categories, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


@pytest.fixture()
def test_log(request: pytest.FixtureRequest) -> logging.Logger:
    """Пишет лог теста в logs/<nodeid>.log и прикладывает файл в Allure."""

    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = config.LOG_DIR / f"{_safe_filename(request.node.nodeid)}.log"

    handler = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    handler.setLevel(logging.DEBUG)
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    root.addHandler(handler)

    logger = logging.getLogger("student_api.tests")
    logger.info("=" * 80)
    logger.info("TEST START: %s", request.node.nodeid)
    logger.info("=" * 80)

    try:
        yield logger
    finally:
        logger.info("=" * 80)
        logger.info("TEST END: %s", request.node.nodeid)
        logger.info("=" * 80)
        handler.flush()
        root.removeHandler(handler)
        handler.close()

        if log_path.exists() and log_path.stat().st_size > 0:
            try:
                allure.attach(
                    log_path.read_text(encoding="utf-8", errors="replace"),
                    name="log",
                    attachment_type=allure.attachment_type.TEXT,
                )
            except Exception:  # pragma: no cover - защита от сбоя плагина
                logging.getLogger(__name__).warning("Не удалось приложить лог %s", log_path)


@pytest.fixture()
def api(test_log: logging.Logger) -> StudentApi:
    client = StudentApi(logger=test_log)
    try:
        yield client
    finally:
        client.close()


class StudentFactory:
    """Создаёт студентов и гарантированно пытается удалить их после теста."""

    def __init__(self, api: StudentApi, logger: logging.Logger) -> None:
        self.api = api
        self.log = logger
        self.created_ids: list[int] = []

    def create(self, **overrides: Any) -> tuple[ApiResponse, dict[str, Any]]:
        payload = student_payload(**overrides)
        response = self.api.create_student(payload)
        if is_success(response):
            student = response.body.get("student") or {}
            student_id = student.get("id")
            if isinstance(student_id, int):
                self.created_ids.append(student_id)
        return response, payload

    def track(self, student_id: int) -> None:
        if student_id not in self.created_ids:
            self.created_ids.append(student_id)

    def cleanup(self) -> None:
        for student_id in reversed(self.created_ids):
            # API обслуживается несколькими узлами; повторяем DELETE, чтобы
            # попытаться удалить запись на каждом из них.
            for attempt in range(1, 4):
                try:
                    response = self.api.delete_student(student_id)
                    self.log.info(
                        "Cleanup DELETE /student/%s (попытка %d): HTTP %s, body=%s",
                        student_id,
                        attempt,
                        response.status_code,
                        response.body,
                    )
                except Exception as exc:  # pragma: no cover - cleanup не должен ронять тест
                    self.log.warning("Cleanup DELETE /student/%s не удался: %s", student_id, exc)


@pytest.fixture()
def student_factory(api: StudentApi, test_log: logging.Logger) -> StudentFactory:
    factory = StudentFactory(api, test_log)
    try:
        yield factory
    finally:
        factory.cleanup()


@pytest.fixture()
def existing_student(api: StudentApi, test_log: logging.Logger) -> dict[str, Any]:
    """Возвращает первого студента из списка (для тестов чтения)."""

    response = api.list_students()
    students = response.body.get("students") if isinstance(response.body, dict) else None
    if not students:
        pytest.skip(f"В API нет студентов для проверки чтения: HTTP {response.status_code}")
    student = students[0]
    test_log.info("Выбран существующий студент: %s", student)
    return student


@pytest.fixture()
def wait_for_student(api: StudentApi, test_log: logging.Logger):
    """Ждёт, пока GET /student/{id} вернёт status=1 (учёт несогласованности узлов)."""

    def wait(student_id: int, attempts: int = config.POLL_ATTEMPTS) -> ApiResponse:
        return retry_until(
            lambda: api.get_student(student_id),
            is_success,
            attempts=attempts,
            interval=config.POLL_INTERVAL,
            description=f"GET /student/{student_id} -> status=1",
            logger=test_log,
        )

    return wait
