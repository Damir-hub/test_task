"""Проверки валидации входных данных.

Часть проверок помечена xfail: это подтверждённые дефекты API, описанные
в BUGS.md. Запуск с --runxfail покажет их как обычные падения.
"""

from __future__ import annotations

import allure
import pytest

from src import assertions as a
from src import config
from src.data import student_payload, update_payload
from src.utils import retry_until

pytestmark = [
    pytest.mark.negative,
    allure.epic("Students API"),
    allure.feature("Валидация данных"),
]


def _update_reaches_student(api, student_id, payload):
    """Повторяет PUT, пока запрос не попадёт в узел, который видит студента."""

    return retry_until(
        lambda: api.update_student(student_id, payload),
        lambda response: "not found" not in str(
            (response.body or {}).get("message", "") if isinstance(response.body, dict) else ""
        ).lower(),
        attempts=config.POLL_ATTEMPTS,
        interval=config.POLL_INTERVAL,
        description="PUT попал в узел со студентом",
    )


# --------------------------------------------------------------------- POST
@allure.story("POST /student")
@allure.title("Создание без обязательного поля {field}")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.parametrize("field", ["name", "email", "phone_no", "gender", "status"])
def test_create_rejects_missing_required_field(api, field):
    payload = student_payload()
    payload.pop(field)

    with allure.step(f"Отправить POST /student без поля {field}"):
        response = api.create_student(payload)

    with allure.step("Проверить отказ без создания студента"):
        a.assert_http_status(response, 200)  # контракт Swagger описывает только 200
        a.assert_api_status(response, 0)
        a.assert_message_contains(response, "Wrong JSON")


@allure.story("POST /student")
@allure.title("Создание с пустым JSON")
@allure.severity(allure.severity_level.NORMAL)
def test_create_rejects_empty_payload(api):
    with allure.step("Отправить POST /student с телом {}"):
        response = api.create_student({})

    with allure.step("Проверить отказ"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Empty JSON, student not created")


@allure.story("POST /student")
@allure.title("Создание с недопустимым gender")
@allure.severity(allure.severity_level.NORMAL)
def test_create_rejects_invalid_gender(api):
    with allure.step("Отправить POST /student с gender=other"):
        response = api.create_student(student_payload(gender="other"))

    with allure.step("Проверить отказ"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Wrong gender, student not created")


@allure.story("POST /student")
@allure.title("Создание с недопустимым status")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.parametrize("status", [2, -1, 9, "1"])
def test_create_rejects_invalid_status(api, status):
    with allure.step(f"Отправить POST /student с status={status!r}"):
        response = api.create_student(student_payload(status=status))

    with allure.step("Проверить отказ"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Wrong status, student not created")


# ---------------------------------------------------------------------- PUT
@allure.story("PUT /student/{student_id}")
@allure.title("Обновление без обязательного поля {field}")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.parametrize("field", ["name", "email", "gender", "status"])
def test_update_rejects_missing_required_field(api, student_factory, wait_for_student, field):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    payload = update_payload()
    payload.pop(field)

    with allure.step(f"Отправить PUT /student/{student_id} без поля {field}"):
        response = _update_reaches_student(api, student_id, payload)

    with allure.step("Проверить отказ без обновления"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message_contains(response, "Wrong JSON")


@allure.story("PUT /student/{student_id}")
@allure.title("Обновление с пустым JSON")
@allure.severity(allure.severity_level.NORMAL)
def test_update_rejects_empty_payload(api, student_factory, wait_for_student):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    with allure.step(f"Отправить PUT /student/{student_id} с телом {{}}"):
        response = _update_reaches_student(api, student_id, {})

    with allure.step("Проверить отказ"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Empty JSON, student not updated")


@allure.story("PUT /student/{student_id}")
@allure.title("Обновление с недопустимым gender")
@allure.severity(allure.severity_level.NORMAL)
def test_update_rejects_invalid_gender(api, student_factory, wait_for_student):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    with allure.step("Отправить PUT с gender=alien"):
        response = _update_reaches_student(api, student_id, update_payload(gender="alien"))

    with allure.step("Проверить отказ"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Wrong gender, student not updated")


@allure.story("PUT /student/{student_id}")
@allure.title("Обновление с недопустимым status")
@allure.severity(allure.severity_level.NORMAL)
def test_update_rejects_invalid_status(api, student_factory, wait_for_student):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    with allure.step("Отправить PUT с status=99"):
        response = _update_reaches_student(api, student_id, update_payload(status=99))

    with allure.step("Проверить отказ"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Wrong status, student not updated")


# ------------------------------------------------------ Подтверждённые баги
@allure.story("POST /student")
@allure.title("Создание с невалидным email")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-007: API принимает email, не соответствующий format=email",
    strict=False,
)
@pytest.mark.parametrize("email", ["not-an-email", "", "user@"])
def test_create_rejects_invalid_email(student_factory, email):
    with allure.step(f"Отправить POST /student с email={email!r}"):
        response, _ = student_factory.create(email=email)

    with allure.step("Ожидать отказ status=0"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)


@allure.story("POST /student")
@allure.title("Создание с невалидным телефоном")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-007: API принимает phone_no произвольного формата",
    strict=False,
)
@pytest.mark.parametrize("phone_no", ["abc", "12", "phone"])
def test_create_rejects_invalid_phone(student_factory, phone_no):
    with allure.step(f"Отправить POST /student с phone_no={phone_no!r}"):
        response, _ = student_factory.create(phone_no=phone_no)

    with allure.step("Ожидать отказ status=0"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)


@allure.story("POST /student")
@allure.title("Создание с именем из пробелов")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-008: API принимает name, состоящий только из пробелов",
    strict=False,
)
def test_create_rejects_whitespace_only_name(student_factory):
    with allure.step("Отправить POST /student с name='   '"):
        response, _ = student_factory.create(name="   ")

    with allure.step("Ожидать отказ status=0"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)


@allure.story("POST /student")
@allure.title("Создание с email=null")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-009: обязательное поле email принимает null",
    strict=False,
)
def test_create_rejects_null_email(student_factory):
    with allure.step("Отправить POST /student с email=null"):
        response, _ = student_factory.create(email=None)

    with allure.step("Ожидать отказ status=0"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)


@allure.story("PUT /student/{student_id}")
@allure.title("Обновление с name=null")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-009: обязательное поле name принимает null при обновлении",
    strict=False,
)
def test_update_rejects_null_name(api, student_factory, wait_for_student):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    with allure.step("Отправить PUT /student/{id} с name=null"):
        response = _update_reaches_student(api, student_id, update_payload(name=None))

    with allure.step("Ожидать отказ status=0"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)


@allure.story("POST /student")
@allure.title("Ошибка валидации должна возвращать HTTP 400")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-010: ошибки валидации возвращаются с HTTP 200 и status=0",
    strict=False,
)
def test_validation_error_uses_http_400(api):
    payload = student_payload()
    payload.pop("email")

    with allure.step("Отправить POST /student без email"):
        response = api.create_student(payload)

    with allure.step("Ожидать HTTP 400 Bad Request"):
        a.assert_http_status(response, 400)

