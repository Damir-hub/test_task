"""РќРµРіР°С‚РёРІРЅС‹Рµ СЃС†РµРЅР°СЂРёРё: РЅРµСЃСѓС‰РµСЃС‚РІСѓСЋС‰РёРµ ID, РЅРµРІРµСЂРЅС‹Рµ РјРµС‚РѕРґС‹, malformed URL."""

from __future__ import annotations

import allure
import pytest

from src import assertions as a

pytestmark = [
    pytest.mark.negative,
    allure.epic("Students API"),
    allure.feature("РћР±СЂР°Р±РѕС‚РєР° РѕС€РёР±РѕРє"),
]

MISSING_ID = 2_000_000_000


@allure.story("GET /student/{student_id}")
@allure.title("GET РЅРµСЃСѓС‰РµСЃС‚РІСѓСЋС‰РµРіРѕ СЃС‚СѓРґРµРЅС‚Р° РґРѕР»Р¶РµРЅ РІРµСЂРЅСѓС‚СЊ 404")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-004: GET РЅРµСЃСѓС‰РµСЃС‚РІСѓСЋС‰РµРіРѕ ID РІРѕР·РІСЂР°С‰Р°РµС‚ HTTP 200 + status=0 РІРјРµСЃС‚Рѕ 404",
    strict=False,
)
def test_get_nonexistent_student_returns_404(api):
    with allure.step(f"РћС‚РїСЂР°РІРёС‚СЊ GET /student/{MISSING_ID}"):
        response = api.get_student(MISSING_ID)

    with allure.step("РћР¶РёРґР°С‚СЊ HTTP 404"):
        a.assert_http_status(response, 404)


@allure.story("GET /student/{student_id}")
@allure.title("GET СЃ РЅРµС‡РёСЃР»РѕРІС‹Рј ID РІРѕР·РІСЂР°С‰Р°РµС‚ 404")
@allure.severity(allure.severity_level.NORMAL)
def test_get_malformed_id_returns_404(api):
    with allure.step("РћС‚РїСЂР°РІРёС‚СЊ GET /student/abc"):
        response = api.get_student("abc")

    with allure.step("РџСЂРѕРІРµСЂРёС‚СЊ HTTP 404"):
        a.assert_http_status(response, 404)


@allure.story("PUT /student/{student_id}")
@allure.title("PUT РЅРµСЃСѓС‰РµСЃС‚РІСѓСЋС‰РµРіРѕ СЃС‚СѓРґРµРЅС‚Р° РґРѕР»Р¶РµРЅ РІРµСЂРЅСѓС‚СЊ 404")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-005: PUT РЅРµСЃСѓС‰РµСЃС‚РІСѓСЋС‰РµРіРѕ ID РІРѕР·РІСЂР°С‰Р°РµС‚ HTTP 200 + status=0 РІРјРµСЃС‚Рѕ 404",
    strict=False,
)
def test_update_nonexistent_student_returns_404(api):
    payload = {
        "name": "No Such Student",
        "email": "no.such.student@example.com",
        "gender": "male",
        "status": 1,
    }

    with allure.step(f"РћС‚РїСЂР°РІРёС‚СЊ PUT /student/{MISSING_ID}"):
        response = api.update_student(MISSING_ID, payload)

    with allure.step("РћР¶РёРґР°С‚СЊ HTTP 404"):
        a.assert_http_status(response, 404)


@allure.story("DELETE /student/{student_id}")
@allure.title("DELETE РЅРµСЃСѓС‰РµСЃС‚РІСѓСЋС‰РµРіРѕ СЃС‚СѓРґРµРЅС‚Р° РґРѕР»Р¶РµРЅ РІРµСЂРЅСѓС‚СЊ 404")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-006: DELETE РЅРµСЃСѓС‰РµСЃС‚РІСѓСЋС‰РµРіРѕ ID РІРѕР·РІСЂР°С‰Р°РµС‚ HTTP 200 + status=1 (СѓСЃРїРµС…)",
    strict=False,
)
def test_delete_nonexistent_student_returns_404(api):
    with allure.step(f"РћС‚РїСЂР°РІРёС‚СЊ DELETE /student/{MISSING_ID}"):
        response = api.delete_student(MISSING_ID)

    with allure.step("РћР¶РёРґР°С‚СЊ HTTP 404"):
        a.assert_http_status(response, 404)


@allure.story("DELETE /student/{student_id}")
@allure.title("РџРѕРІС‚РѕСЂРЅРѕРµ СѓРґР°Р»РµРЅРёРµ СЃС‚СѓРґРµРЅС‚Р° РґРѕР»Р¶РЅРѕ РІРµСЂРЅСѓС‚СЊ 404")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.bug
@pytest.mark.xfail(
    reason="BUG-006: РїРѕРІС‚РѕСЂРЅС‹Р№ DELETE РѕС‚РІРµС‡Р°РµС‚ status=1, С…РѕС‚СЏ СЂРµСЃСѓСЂСЃ СѓР¶Рµ СѓРґР°Р»С‘РЅ",
    strict=False,
)
def test_delete_student_twice_returns_404(api, student_factory, wait_for_student):
    created, _ = student_factory.create()
    student_id = created.body["student"]["id"]
    wait_for_student(student_id)

    with allure.step("РЈРґР°Р»РёС‚СЊ СЃС‚СѓРґРµРЅС‚Р° РїРµСЂРІС‹Р№ СЂР°Р·"):
        first = api.delete_student(student_id)
        a.assert_http_status(first, 200)
        a.assert_api_status(first, 1)

    with allure.step("РЈРґР°Р»РёС‚СЊ С‚РѕРіРѕ Р¶Рµ СЃС‚СѓРґРµРЅС‚Р° РїРѕРІС‚РѕСЂРЅРѕ"):
        second = api.delete_student(student_id)

    with allure.step("РћР¶РёРґР°С‚СЊ HTTP 404"):
        a.assert_http_status(second, 404)


@allure.story("РњРµС‚РѕРґС‹ РєРѕР»Р»РµРєС†РёРё")
@allure.title("PUT /student РЅРµ РїРѕРґРґРµСЂР¶РёРІР°РµС‚СЃСЏ")
@allure.severity(allure.severity_level.MINOR)
def test_put_collection_is_not_allowed(api):
    with allure.step("РћС‚РїСЂР°РІРёС‚СЊ PUT /student"):
        response = api.request("PUT", "/student", {})

    with allure.step("РџСЂРѕРІРµСЂРёС‚СЊ HTTP 405"):
        a.assert_http_status(response, 405)


@allure.story("РњРµС‚РѕРґС‹ СЌР»РµРјРµРЅС‚Р°")
@allure.title("POST /student/{id} РЅРµ РїРѕРґРґРµСЂР¶РёРІР°РµС‚СЃСЏ")
@allure.severity(allure.severity_level.MINOR)
def test_post_item_is_not_allowed(api):
    with allure.step("РћС‚РїСЂР°РІРёС‚СЊ POST /student/1"):
        response = api.request("POST", "/student/1", {})

    with allure.step("РџСЂРѕРІРµСЂРёС‚СЊ HTTP 405"):
        a.assert_http_status(response, 405)

