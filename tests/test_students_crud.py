"""Позитивные сценарии CRUD: GET, POST, PUT, DELETE."""

from __future__ import annotations

import allure
import pytest

from src import assertions as a
from src import config
from src.data import update_payload
from src.utils import is_success, retry_until

pytestmark = [
    pytest.mark.regression,
    allure.epic("Students API"),
    allure.feature("CRUD операции со студентами"),
]


@allure.story("GET /student")
@allure.title("Получение списка студентов")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
def test_get_students_list(api, test_log):
    with allure.step("Отправить GET /student"):
        response = api.list_students()

    with allure.step("Проверить HTTP 200 и бизнес-статус 1"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 1)

    with allure.step("Проверить, что список не пуст и ID уникальны"):
        students = response.body["students"]
        assert isinstance(students, list), f"students должен быть списком, получено {type(students)}"
        assert students, "Список студентов пуст"
        ids = [student["id"] for student in students]
        assert len(ids) == len(set(ids)), "В списке студентов есть дубликаты id"
        test_log.info("Получено студентов: %d, уникальных id: %d", len(ids), len(set(ids)))

    with allure.step("Проверить обязательные поля каждого элемента"):
        for student in students:
            assert isinstance(student, dict), f"Элемент списка не объект: {student!r}"
            missing = a.REQUIRED_STUDENT_FIELDS - set(student)
            assert not missing, f"У студента id={student.get('id')} нет полей {sorted(missing)}"

    allure.attach(
        f"students={len(students)}, first_id={ids[0]}, last_id={ids[-1]}",
        name="Сводка по списку",
        attachment_type=allure.attachment_type.TEXT,
    )


@allure.story("GET /student/{student_id}")
@allure.title("Получение студента по ID")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
def test_get_student_by_id(api, existing_student, wait_for_student):
    student_id = existing_student["id"]

    with allure.step(f"Запросить GET /student/{student_id} до успешного ответа"):
        response = wait_for_student(student_id)

    with allure.step("Проверить HTTP 200, status=1 и схему Student"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 1)
        student = response.body["student"]
        a.assert_student_schema(student)
        assert student["id"] == student_id, (
            f"Вернулся другой студент: ожидался id={student_id}, получен {student['id']}"
        )


@allure.story("POST /student")
@allure.title("Создание нового студента")
@allure.severity(allure.severity_level.BLOCKER)
@pytest.mark.smoke
def test_create_student(student_factory):
    with allure.step("Отправить POST /student с валидными данными"):
        response, payload = student_factory.create()

    with allure.step("Проверить HTTP 200, status=1 и сообщение об успехе"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 1)
        a.assert_message(response, "Student created successfully")

    with allure.step("Проверить, что ответ содержит созданного студента по схеме"):
        student = response.body["student"]
        a.assert_student_schema(student, expected=payload)

    with allure.step("Проверить, что сервер присвоил положительный integer id"):
        assert isinstance(student["id"], int) and student["id"] > 0, (
            f"Некорректный id: {student['id']!r}"
        )


@allure.story("POST /student")
@allure.title("Создание студента с дополнительным полем")
@allure.severity(allure.severity_level.NORMAL)
def test_create_student_ignores_unknown_field(student_factory):
    with allure.step("Отправить POST /student с полем age, которого нет в схеме"):
        response, _ = student_factory.create(age=20)

    with allure.step("Проверить успешное создание"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 1)

    with allure.step("Проверить, что неизвестное поле не попало в ответ"):
        student = response.body["student"]
        a.assert_student_schema(student)
        assert "age" not in student, f"Сервер вернул неизвестное поле age: {student!r}"


@allure.story("PUT /student/{student_id}")
@allure.title("Обновление данных студента")
@allure.severity(allure.severity_level.CRITICAL)
def test_update_student_returns_new_values(api, student_factory, wait_for_student, test_log):
    with allure.step("Создать студента и дождаться его чтения"):
        created, _ = student_factory.create()
        a.assert_api_status(created, 1)
        student_id = created.body["student"]["id"]
        wait_for_student(student_id)

    update = update_payload()

    with allure.step(f"Отправить PUT /student/{student_id} до успешного ответа"):
        response = retry_until(
            lambda: api.update_student(student_id, update),
            is_success,
            attempts=config.POLL_ATTEMPTS,
            interval=config.POLL_INTERVAL,
            description=f"PUT /student/{student_id} -> status=1",
            logger=test_log,
        )

    with allure.step("Проверить HTTP 200, status=1 и сообщение об успехе"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 1)
        a.assert_message(response, "Student updated successfully")

    with allure.step("Проверить, что ответ содержит новые значения полей"):
        student = response.body["student"]
        assert student["id"] == student_id
        assert student["name"] == update["name"]
        assert student["email"] == update["email"]
        assert student["gender"] == update["gender"]
        # Для этого теста сравниваем статус лояльно: отдельный тест ниже
        # фиксирует нарушение типа status в ответе PUT.
        assert str(student["status"]) == str(update["status"])


@allure.story("PUT /student/{student_id}")
@allure.title("Схема ответа PUT: status должен быть integer")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-003: PUT /student/{id} возвращает status строкой ('0'/'1') вместо integer",
    strict=False,
)
def test_update_student_response_status_is_integer(api, student_factory, wait_for_student, test_log):
    with allure.step("Создать студента и дождаться его чтения"):
        created, _ = student_factory.create()
        student_id = created.body["student"]["id"]
        wait_for_student(student_id)

    update = update_payload(status=0)

    with allure.step("Обновить студента и получить успешный ответ"):
        response = retry_until(
            lambda: api.update_student(student_id, update),
            is_success,
            attempts=config.POLL_ATTEMPTS,
            interval=config.POLL_INTERVAL,
            logger=test_log,
        )

    with allure.step("Проверить тип status в объекте student по Swagger-схеме"):
        a.assert_http_status(response, 200)
        a.assert_student_schema(response.body["student"])


@allure.story("DELETE /student/{student_id}")
@allure.title("Удаление студента")
@allure.severity(allure.severity_level.CRITICAL)
def test_delete_student_returns_success(api, student_factory, wait_for_student):
    with allure.step("Создать студента и дождаться его чтения"):
        created, _ = student_factory.create()
        student_id = created.body["student"]["id"]
        wait_for_student(student_id)

    with allure.step(f"Отправить DELETE /student/{student_id}"):
        response = api.delete_student(student_id)

    with allure.step("Проверить HTTP 200, status=1 и сообщение об успехе"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 1)
        a.assert_message(response, "Student deleted successfully")
