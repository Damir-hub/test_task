"""Негативные сценарии: несуществующие ID, неверные методы, malformed URL."""

from __future__ import annotations

import allure
import pytest

from src import assertions as a

pytestmark = [
    pytest.mark.negative,
    allure.epic("Students API"),
    allure.feature("Обработка ошибок"),
]

MISSING_ID = 2_000_000_000


@allure.story("GET /student/{student_id}")
@allure.title("GET несуществующего студента должен вернуть 404")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-004: GET несуществующего ID возвращает HTTP 200 + status=0 вместо 404",
    strict=False,
)
def test_get_nonexistent_student_returns_404(api):
    with allure.step(f"Отправить GET /student/{MISSING_ID}"):
        response = api.get_student(MISSING_ID)

    with allure.step("Ожидать HTTP 404"):
        a.assert_http_status(response, 404)


@allure.story("GET /student/{student_id}")
@allure.title("GET с нечисловым ID возвращает 404")
@allure.severity(allure.severity_level.NORMAL)
def test_get_malformed_id_returns_404(api):
    with allure.step("Отправить GET /student/abc"):
        response = api.get_student("abc")

    with allure.step("Проверить HTTP 404"):
        a.assert_http_status(response, 404)


@allure.story("PUT /student/{student_id}")
@allure.title("PUT несуществующего студента должен вернуть 404")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-005: PUT несуществующего ID возвращает HTTP 200 + status=0 вместо 404",
    strict=False,
)
def test_update_nonexistent_student_returns_404(api):
    payload = {
        "name": "No Such Student",
        "email": "no.such.student@example.com",
        "gender": "male",
        "status": 1,
    }

    with allure.step(f"Отправить PUT /student/{MISSING_ID}"):
        response = api.update_student(MISSING_ID, payload)

    with allure.step("Ожидать HTTP 404"):
        a.assert_http_status(response, 404)


@allure.story("DELETE /student/{student_id}")
@allure.title("DELETE несуществующего студента должен вернуть 404")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-006: DELETE несуществующего ID возвращает HTTP 200 + status=1 (успех)",
    strict=False,
)
def test_delete_nonexistent_student_returns_404(api):
    with allure.step(f"Отправить DELETE /student/{MISSING_ID}"):
        response = api.delete_student(MISSING_ID)

    with allure.step("Ожидать HTTP 404"):
        a.assert_http_status(response, 404)


@allure.story("DELETE /student/{student_id}")
@allure.title("Повторное удаление студента должно вернуть 404")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-006: повторный DELETE отвечает status=1, хотя ресурс уже удалён",
    strict=False,
)
def test_delete_student_twice_returns_404(api, student_factory, wait_for_student):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    with allure.step("Удалить студента первый раз"):
        first = api.delete_student(student_id)
        a.assert_http_status(first, 200)
        a.assert_api_status(first, 1)

    with allure.step("Удалить того же студента повторно"):
        second = api.delete_student(student_id)

    with allure.step("Ожидать HTTP 404"):
        a.assert_http_status(second, 404)


@allure.story("Методы коллекции")
@allure.title("PUT /student не поддерживается")
@allure.severity(allure.severity_level.MINOR)
def test_put_collection_is_not_allowed(api):
    with allure.step("Отправить PUT /student"):
        response = api.request("PUT", "/student", {})

    with allure.step("Проверить HTTP 405"):
        a.assert_http_status(response, 405)


@allure.story("Методы элемента")
@allure.title("POST /student/{id} не поддерживается")
@allure.severity(allure.severity_level.MINOR)
def test_post_item_is_not_allowed(api):
    with allure.step("Отправить POST /student/1"):
        response = api.request("POST", "/student/1", {})

    with allure.step("Проверить HTTP 405"):
        a.assert_http_status(response, 405)


