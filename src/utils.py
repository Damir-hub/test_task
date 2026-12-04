"""Вспомогательные функции ожидания.

API демонстрирует несогласованность чтения между узлами, поэтому часть
проверок вынужденно повторяет запросы. Это не маскирует дефекты: отдельные
тесты в test_consistency.py проверяют именно немедленную согласованность.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Callable, TypeVar

from src import config

T = TypeVar("T")


def retry_until(
    action: Callable[[], T],
    predicate: Callable[[T], bool],
    *,
    attempts: int = config.POLL_ATTEMPTS,
    interval: float = config.POLL_INTERVAL,
    description: str = "условие",
    logger: logging.Logger | None = None,
) -> T:
    """Повторяет action, пока predicate не вернёт True, и возвращает последний результат."""

    log = logger or logging.getLogger("student_api.retry")
    last: T | None = None
    for attempt in range(1, attempts + 1):
        last = action()
        if predicate(last):
            return last
        if attempt < attempts:
            log.info("Попытка %d/%d не удалась (%s), пауза %.2f с", attempt, attempts, description, interval)
            time.sleep(interval)
    log.warning("Условие %r не выполнено за %d попыток", description, attempts)
    assert last is not None
    return last


def is_success(response: Any) -> bool:
    return (
        getattr(response, "status_code", None) == 200
        and isinstance(getattr(response, "body", None), dict)
        and response.body.get("status") == 1
    )
