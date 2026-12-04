"""Проверки согласованности чтения/записи.

API отвечает с нескольких узлов, поэтому один и тот же студент может быть
виден в одном запросе и отсутствовать в следующем. Эти тесты фиксируют
именно такое поведение как дефект, а не маскируют его retry-логикой.
"""

from __future__ import annotations

import allure
import pytest

from src import assertions as a
from src import config
from src.data import update_payload
from src.utils import is_success, retry_until

pytestmark = [
    pytest.mark.consistency,
    allure.epic("Students API"),
    allure.feature("Согласованность данных"),
]


def _create_students(factory, count: int):
    students = []
    for _ in range(count):
        created, _ = factory.create()
        a.assert_http_status(created, 200)
        a.assert_api_status(created, 1)
        students.append(created.body["student"])
    return students


@allure.story("POST → GET")
@allure.title("Созданные студенты должны быть сразу доступны по ID")
@allure.severity(allure.severity_level.BLOCKER)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-001: GET сразу после успешного POST может вернуть 'Student not found'",
    strict=False,
)
def test_created_students_are_immediately_readable(api, student_factory, test_log):
    with allure.step("Создать 5 студентов через POST /student"):
        students = _create_students(student_factory, 5)

    with allure.step("Для каждого студента выполнить по 3 GET /student/{id}"):
        missing = []
        for student in students:
            student_id = student["id"]
            for _ in range(3):
                response = api.get_student(student_id)
                test_log.info(
                    "GET /student/%s -> HTTP %s, body=%s",
                    student_id,
                    response.status_code,
                    response.body,
                )
                if not isinstance(response.body, dict) or response.body.get("status") != 1:
                    missing.append((student_id, response.body))

    with allure.step("Проверить, что все созданные студенты найдены во всех чтениях"):
        assert not missing, (
            f"Создано {len(students)} студентов, но {len(missing)} чтений вернули "
            f"'Student not found': {missing}"
        )


@allure.story("POST → GET /student")
@allure.title("Созданные студенты должны появляться в списке")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-001: список студентов может не содержать только что созданные записи",
    strict=False,
)
def test_created_students_appear_in_list(api, student_factory):
    with allure.step("Создать 5 студентов"):
        students = _create_students(student_factory, 5)
        expected_ids = {student["id"] for student in students}

    with allure.step("Трижды запросить GET /student"):
        lists = [api.list_students() for _ in range(3)]

    with allure.step("Проверить наличие всех ID во всех ответах списка"):
        for index, response in enumerate(lists, start=1):
            a.assert_http_status(response, 200)
            ids = {student["id"] for student in response.body.get("students", [])}
            missing = expected_ids - ids
            assert not missing, (
                f"В ответе списка #{index} отсутствуют созданные ID: {sorted(missing)}"
            )


@allure.story("PUT → GET")
@allure.title("Обновлённое имя должно быть видно во всех последующих чтениях")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-002: после успешного PUT часть GET-запросов возвращает старые данные",
    strict=False,
)
def test_updated_name_is_visible_in_all_reads(
    api, student_factory, wait_for_student, test_log
):
    with allure.step("Создать студента и дождаться его чтения"):
        created, _ = student_factory.create()
        student_id = created.body["student"]["id"]
        wait_for_student(student_id)

    update = update_payload()

    with allure.step("Обновить студента через PUT"):
        updated = retry_until(
            lambda: api.update_student(student_id, update),
            is_success,
            attempts=config.POLL_ATTEMPTS,
            interval=config.POLL_INTERVAL,
            logger=test_log,
        )
        a.assert_api_status(updated, 1)

    with allure.step("Прочитать студента 8 раз и проверить имя"):
        observations = [api.get_student(student_id) for _ in range(8)]

    with allure.step("Проверить, что во всех чтениях новое имя"):
        stale = [
            response.body
            for response in observations
            if not isinstance(response.body, dict)
            or response.body.get("status") != 1
            or response.body.get("student", {}).get("name") != update["name"]
        ]
        assert not stale, (
            f"После успешного PUT ожидалось name={update['name']!r} во всех ответах, "
            f"но получены устаревшие/пустые: {stale}"
        )


@allure.story("PUT → GET")
@allure.title("Обновлённый gender должен сохраняться")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-002: PUT принимает gender=female, но GET возвращает старое значение male",
    strict=False,
)
def test_updated_gender_is_persisted(api, student_factory, wait_for_student, test_log):
    with allure.step("Создать студента с gender=male"):
        created, _ = student_factory.create(gender="male")
        student_id = created.body["student"]["id"]
        wait_for_student(student_id)

    update = update_payload(gender="female")

    with allure.step("Обновить студента с gender=female"):
        updated = retry_until(
            lambda: api.update_student(student_id, update),
            is_success,
            attempts=config.POLL_ATTEMPTS,
            interval=config.POLL_INTERVAL,
            logger=test_log,
        )
        a.assert_api_status(updated, 1)

    with allure.step("Многократно прочитать студента"):
        observations = [api.get_student(student_id) for _ in range(20)]

    with allure.step("Проверить, что все найденные записи имеют gender=female"):
        found = [
            response.body["student"]
            for response in observations
            if isinstance(response.body, dict)
            and response.body.get("status") == 1
            and response.body.get("student")
        ]
        assert found, "Студент не найден ни в одном из 20 GET-запросов"
        wrong = [student for student in found if student.get("gender") != "female"]
        test_log.info(
            "После PUT gender: найдено %d записей, из них с gender=male: %d",
            len(found),
            len(wrong),
        )
        assert not wrong, f"gender не обновился: {wrong}"
