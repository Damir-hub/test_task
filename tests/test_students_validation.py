"""РџСЂРѕРІРµСЂРєРё РІР°Р»РёРґР°С†РёРё РІС…РѕРґРЅС‹С… РґР°РЅРЅС‹С….

Р§Р°СЃС‚СЊ РїСЂРѕРІРµСЂРѕРє РїРѕРјРµС‡РµРЅР° xfail: СЌС‚Рѕ РїРѕРґС‚РІРµСЂР¶РґС‘РЅРЅС‹Рµ РґРµС„РµРєС‚С‹ API, РѕРїРёСЃР°РЅРЅС‹Рµ
РІ BUGS.md. Р—Р°РїСѓСЃРє СЃ --runxfail РїРѕРєР°Р¶РµС‚ РёС… РєР°Рє РѕР±С‹С‡РЅС‹Рµ РїР°РґРµРЅРёСЏ.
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
    allure.feature("Р’Р°Р»РёРґР°С†РёСЏ РґР°РЅРЅС‹С…"),
]


def _update_reaches_student(api, student_id, payload):
    """РџРѕРІС‚РѕСЂСЏРµС‚ PUT, РїРѕРєР° Р·Р°РїСЂРѕСЃ РЅРµ РїРѕРїР°РґС‘С‚ РІ СѓР·РµР», РєРѕС‚РѕСЂС‹Р№ РІРёРґРёС‚ СЃС‚СѓРґРµРЅС‚Р°."""

    return retry_until(
        lambda: api.update_student(student_id, payload),
        lambda response: "not found" not in str(
            (response.body or {}).get("message", "") if isinstance(response.body, dict) else ""
        ).lower(),
        attempts=config.POLL_ATTEMPTS,
        interval=config.POLL_INTERVAL,
        description="PUT РїРѕРїР°Р» РІ СѓР·РµР» СЃРѕ СЃС‚СѓРґРµРЅС‚РѕРј",
    )


# --------------------------------------------------------------------- POST
@allure.story("POST /student")
@allure.title("РЎРѕР·РґР°РЅРёРµ Р±РµР· РѕР±СЏР·Р°С‚РµР»СЊРЅРѕРіРѕ РїРѕР»СЏ {field}")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.parametrize("field", ["name", "email", "phone_no", "gender", "status"])
def test_create_rejects_missing_required_field(api, field):
    payload = student_payload()
    payload.pop(field)

    with allure.step(f"РћС‚РїСЂР°РІРёС‚СЊ POST /student Р±РµР· РїРѕР»СЏ {field}"):
        response = api.create_student(payload)

    with allure.step("РџСЂРѕРІРµСЂРёС‚СЊ РѕС‚РєР°Р· Р±РµР· СЃРѕР·РґР°РЅРёСЏ СЃС‚СѓРґРµРЅС‚Р°"):
        a.assert_http_status(response, 200)  # РєРѕРЅС‚СЂР°РєС‚ Swagger РѕРїРёСЃС‹РІР°РµС‚ С‚РѕР»СЊРєРѕ 200
        a.assert_api_status(response, 0)
        a.assert_message_contains(response, "Wrong JSON")


@allure.story("POST /student")
@allure.title("РЎРѕР·РґР°РЅРёРµ СЃ РїСѓСЃС‚С‹Рј JSON")
@allure.severity(allure.severity_level.NORMAL)
def test_create_rejects_empty_payload(api):
    with allure.step("РћС‚РїСЂР°РІРёС‚СЊ POST /student СЃ С‚РµР»РѕРј {}"):
        response = api.create_student({})

    with allure.step("РџСЂРѕРІРµСЂРёС‚СЊ РѕС‚РєР°Р·"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Empty JSON, student not created")


@allure.story("POST /student")
@allure.title("РЎРѕР·РґР°РЅРёРµ СЃ РЅРµРґРѕРїСѓСЃС‚РёРјС‹Рј gender")
@allure.severity(allure.severity_level.NORMAL)
def test_create_rejects_invalid_gender(api):
    with allure.step("РћС‚РїСЂР°РІРёС‚СЊ POST /student СЃ gender=other"):
        response = api.create_student(student_payload(gender="other"))

    with allure.step("РџСЂРѕРІРµСЂРёС‚СЊ РѕС‚РєР°Р·"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Wrong gender, student not created")


@allure.story("POST /student")
@allure.title("РЎРѕР·РґР°РЅРёРµ СЃ РЅРµРґРѕРїСѓСЃС‚РёРјС‹Рј status")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.parametrize("status", [2, -1, 9, "1"])
def test_create_rejects_invalid_status(api, status):
    with allure.step(f"РћС‚РїСЂР°РІРёС‚СЊ POST /student СЃ status={status!r}"):
        response = api.create_student(student_payload(status=status))

    with allure.step("РџСЂРѕРІРµСЂРёС‚СЊ РѕС‚РєР°Р·"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Wrong status, student not created")


# ---------------------------------------------------------------------- PUT
@allure.story("PUT /student/{student_id}")
@allure.title("РћР±РЅРѕРІР»РµРЅРёРµ Р±РµР· РѕР±СЏР·Р°С‚РµР»СЊРЅРѕРіРѕ РїРѕР»СЏ {field}")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.parametrize("field", ["name", "email", "gender", "status"])
def test_update_rejects_missing_required_field(api, student_factory, wait_for_student, field):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    payload = update_payload()
    payload.pop(field)

    with allure.step(f"РћС‚РїСЂР°РІРёС‚СЊ PUT /student/{student_id} Р±РµР· РїРѕР»СЏ {field}"):
        response = _update_reaches_student(api, student_id, payload)

    with allure.step("РџСЂРѕРІРµСЂРёС‚СЊ РѕС‚РєР°Р· Р±РµР· РѕР±РЅРѕРІР»РµРЅРёСЏ"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message_contains(response, "Wrong JSON")


@allure.story("PUT /student/{student_id}")
@allure.title("РћР±РЅРѕРІР»РµРЅРёРµ СЃ РїСѓСЃС‚С‹Рј JSON")
@allure.severity(allure.severity_level.NORMAL)
def test_update_rejects_empty_payload(api, student_factory, wait_for_student):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    with allure.step(f"РћС‚РїСЂР°РІРёС‚СЊ PUT /student/{student_id} СЃ С‚РµР»РѕРј {{}}"):
        response = _update_reaches_student(api, student_id, {})

    with allure.step("РџСЂРѕРІРµСЂРёС‚СЊ РѕС‚РєР°Р·"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Empty JSON, student not updated")


@allure.story("PUT /student/{student_id}")
@allure.title("РћР±РЅРѕРІР»РµРЅРёРµ СЃ РЅРµРґРѕРїСѓСЃС‚РёРјС‹Рј gender")
@allure.severity(allure.severity_level.NORMAL)
def test_update_rejects_invalid_gender(api, student_factory, wait_for_student):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    with allure.step("РћС‚РїСЂР°РІРёС‚СЊ PUT СЃ gender=alien"):
        response = _update_reaches_student(api, student_id, update_payload(gender="alien"))

    with allure.step("РџСЂРѕРІРµСЂРёС‚СЊ РѕС‚РєР°Р·"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Wrong gender, student not updated")


@allure.story("PUT /student/{student_id}")
@allure.title("РћР±РЅРѕРІР»РµРЅРёРµ СЃ РЅРµРґРѕРїСѓСЃС‚РёРјС‹Рј status")
@allure.severity(allure.severity_level.NORMAL)
def test_update_rejects_invalid_status(api, student_factory, wait_for_student):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    with allure.step("РћС‚РїСЂР°РІРёС‚СЊ PUT СЃ status=99"):
        response = _update_reaches_student(api, student_id, update_payload(status=99))

    with allure.step("РџСЂРѕРІРµСЂРёС‚СЊ РѕС‚РєР°Р·"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)
        a.assert_message(response, "Wrong status, student not updated")


# ------------------------------------------------------ РџРѕРґС‚РІРµСЂР¶РґС‘РЅРЅС‹Рµ Р±Р°РіРё
@allure.story("POST /student")
@allure.title("РЎРѕР·РґР°РЅРёРµ СЃ РЅРµРІР°Р»РёРґРЅС‹Рј email")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-007: API РїСЂРёРЅРёРјР°РµС‚ email, РЅРµ СЃРѕРѕС‚РІРµС‚СЃС‚РІСѓСЋС‰РёР№ format=email",
    strict=False,
)
@pytest.mark.parametrize("email", ["not-an-email", "", "user@"])
def test_create_rejects_invalid_email(student_factory, email):
    with allure.step(f"РћС‚РїСЂР°РІРёС‚СЊ POST /student СЃ email={email!r}"):
        response, _ = student_factory.create(email=email)

    with allure.step("РћР¶РёРґР°С‚СЊ РѕС‚РєР°Р· status=0"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)


@allure.story("POST /student")
@allure.title("РЎРѕР·РґР°РЅРёРµ СЃ РЅРµРІР°Р»РёРґРЅС‹Рј С‚РµР»РµС„РѕРЅРѕРј")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-007: API РїСЂРёРЅРёРјР°РµС‚ phone_no РїСЂРѕРёР·РІРѕР»СЊРЅРѕРіРѕ С„РѕСЂРјР°С‚Р°",
    strict=False,
)
@pytest.mark.parametrize("phone_no", ["abc", "12", "phone"])
def test_create_rejects_invalid_phone(student_factory, phone_no):
    with allure.step(f"РћС‚РїСЂР°РІРёС‚СЊ POST /student СЃ phone_no={phone_no!r}"):
        response, _ = student_factory.create(phone_no=phone_no)

    with allure.step("РћР¶РёРґР°С‚СЊ РѕС‚РєР°Р· status=0"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)


@allure.story("POST /student")
@allure.title("РЎРѕР·РґР°РЅРёРµ СЃ РёРјРµРЅРµРј РёР· РїСЂРѕР±РµР»РѕРІ")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-008: API РїСЂРёРЅРёРјР°РµС‚ name, СЃРѕСЃС‚РѕСЏС‰РёР№ С‚РѕР»СЊРєРѕ РёР· РїСЂРѕР±РµР»РѕРІ",
    strict=False,
)
def test_create_rejects_whitespace_only_name(student_factory):
    with allure.step("РћС‚РїСЂР°РІРёС‚СЊ POST /student СЃ name='   '"):
        response, _ = student_factory.create(name="   ")

    with allure.step("РћР¶РёРґР°С‚СЊ РѕС‚РєР°Р· status=0"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)


@allure.story("POST /student")
@allure.title("РЎРѕР·РґР°РЅРёРµ СЃ email=null")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-009: РѕР±СЏР·Р°С‚РµР»СЊРЅРѕРµ РїРѕР»Рµ email РїСЂРёРЅРёРјР°РµС‚ null",
    strict=False,
)
def test_create_rejects_null_email(student_factory):
    with allure.step("РћС‚РїСЂР°РІРёС‚СЊ POST /student СЃ email=null"):
        response, _ = student_factory.create(email=None)

    with allure.step("РћР¶РёРґР°С‚СЊ РѕС‚РєР°Р· status=0"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)


@allure.story("PUT /student/{student_id}")
@allure.title("РћР±РЅРѕРІР»РµРЅРёРµ СЃ name=null")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-009: РѕР±СЏР·Р°С‚РµР»СЊРЅРѕРµ РїРѕР»Рµ name РїСЂРёРЅРёРјР°РµС‚ null РїСЂРё РѕР±РЅРѕРІР»РµРЅРёРё",
    strict=False,
)
def test_update_rejects_null_name(api, student_factory, wait_for_student):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    with allure.step("РћС‚РїСЂР°РІРёС‚СЊ PUT /student/{id} СЃ name=null"):
        response = _update_reaches_student(api, student_id, update_payload(name=None))

    with allure.step("РћР¶РёРґР°С‚СЊ РѕС‚РєР°Р· status=0"):
        a.assert_http_status(response, 200)
        a.assert_api_status(response, 0)


@allure.story("POST /student")
@allure.title("РћС€РёР±РєР° РІР°Р»РёРґР°С†РёРё РґРѕР»Р¶РЅР° РІРѕР·РІСЂР°С‰Р°С‚СЊ HTTP 400")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-010: РѕС€РёР±РєРё РІР°Р»РёРґР°С†РёРё РІРѕР·РІСЂР°С‰Р°СЋС‚СЃСЏ СЃ HTTP 200 Рё status=0",
    strict=False,
)
def test_validation_error_uses_http_400(api):
    payload = student_payload()
    payload.pop("email")

    with allure.step("РћС‚РїСЂР°РІРёС‚СЊ POST /student Р±РµР· email"):
        response = api.create_student(payload)

    with allure.step("РћР¶РёРґР°С‚СЊ HTTP 400 Bad Request"):
        a.assert_http_status(response, 400)

