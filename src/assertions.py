"""Проверки контракта Students API.

Сообщения об ошибках содержат тело ответа, чтобы в Allure было видно,
что именно вернул сервер.
"""

from __future__ import annotations

import re
from typing import Any

from src.api_client import ApiResponse

REQUIRED_STUDENT_FIELDS = {"id", "name", "email", "phone_no", "gender", "status"}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?\d{7,15}$")


def assert_http_status(response: ApiResponse, expected: int) -> None:
    assert response.status_code == expected, (
        f"Ожидался HTTP {expected}, получен {response.status_code}. "
        f"Тело ответа: {response.text[:1000]}"
    )


def assert_api_status(response: ApiResponse, expected: int) -> None:
    assert isinstance(response.body, dict), (
        f"Ожидался JSON-объект, получен {type(response.body).__name__}: "
        f"{response.text[:500]}"
    )
    actual = response.body.get("status")
    assert actual == expected, (
        f"Ожидался status={expected}, получен status={actual!r}. "
        f"Ответ: {response.text[:1000]}"
    )


def assert_message(response: ApiResponse, expected: str) -> None:
    assert isinstance(response.body, dict), f"Ожидался JSON-объект: {response.text[:500]}"
    actual = response.body.get("message")
    assert actual == expected, f"Ожидалось message={expected!r}, получено {actual!r}"


def assert_message_contains(response: ApiResponse, fragment: str) -> None:
    assert isinstance(response.body, dict), f"Ожидался JSON-объект: {response.text[:500]}"
    actual = response.body.get("message") or ""
    assert fragment in actual, f"Ожидалась подстрока {fragment!r} в message, получено {actual!r}"


def assert_error_response(response: ApiResponse, message_contains: str | None = None) -> None:
    assert_api_status(response, 0)
    if message_contains:
        assert_message_contains(response, message_contains)


def assert_student_schema(student: Any, *, expected: dict[str, Any] | None = None) -> None:
    """Проверяет обязательные поля и типы по Swagger-схеме Student."""

    assert isinstance(student, dict), f"Студент должен быть объектом, получено: {student!r}"
    missing = REQUIRED_STUDENT_FIELDS - set(student)
    assert not missing, f"В объекте студента нет полей: {sorted(missing)}; student={student!r}"

    assert isinstance(student["id"], int) and not isinstance(student["id"], bool), (
        f"id должен быть integer, получено {student['id']!r}"
    )
    assert student["id"] > 0, f"id должен быть положительным, получено {student['id']!r}"
    assert isinstance(student["name"], str) and student["name"].strip(), (
        f"name должен быть непустой строкой, получено {student['name']!r}"
    )
    assert isinstance(student["email"], str) and EMAIL_RE.match(student["email"]), (
        f"email должен соответствовать format=email, получено {student['email']!r}"
    )
    assert isinstance(student["phone_no"], str) and PHONE_RE.match(student["phone_no"]), (
        f"phone_no имеет неверный формат: {student['phone_no']!r}"
    )
    assert student["gender"] in {"male", "female"}, (
        f"gender должен быть male/female, получено {student['gender']!r}"
    )
    assert isinstance(student["status"], int) and not isinstance(student["status"], bool), (
        f"status должен быть integer, получено {student['status']!r} ({type(student['status']).__name__})"
    )
    assert student["status"] in {0, 1}, f"status должен быть 0 или 1, получено {student['status']!r}"

    if expected is not None:
        for field, value in expected.items():
            if field in student:
                assert student[field] == value, (
                    f"Поле {field}: ожидалось {value!r}, получено {student[field]!r}"
                )
