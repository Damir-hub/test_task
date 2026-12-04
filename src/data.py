"""Генераторы тестовых данных.

Email/телефон/имя уникальны для каждого студента, чтобы не пересекаться
с данными других тестов и с ограничением уникальности name+phone_no.
"""

from __future__ import annotations

import secrets
import uuid
from typing import Any


def unique_suffix() -> str:
    return uuid.uuid4().hex[:10]


def student_payload(**overrides: Any) -> dict[str, Any]:
    suffix = unique_suffix()
    payload: dict[str, Any] = {
        "name": f"QA Student {suffix}",
        "email": f"qa.student.{suffix}@example.com",
        "phone_no": f"+7999{secrets.randbelow(10_000_000):07d}",
        "gender": "male",
        "status": 1,
    }
    payload.update(overrides)
    return payload


def update_payload(**overrides: Any) -> dict[str, Any]:
    suffix = unique_suffix()
    payload: dict[str, Any] = {
        "name": f"QA Updated {suffix}",
        "email": f"qa.updated.{suffix}@example.com",
        "gender": "female",
        "status": 0,
    }
    payload.update(overrides)
    return payload
