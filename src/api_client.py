"""HTTP-РєР»РёРµРЅС‚ РґР»СЏ Students API.

РљР»РёРµРЅС‚ РЅРµ Р±СЂРѕСЃР°РµС‚ РёСЃРєР»СЋС‡РµРЅРёСЏ РЅР° 4xx/5xx: С‚РµСЃС‚С‹ СЃР°РјРё РїСЂРѕРІРµСЂСЏСЋС‚ РєРѕРґ РѕС‚РІРµС‚Р°
Рё Р±РёР·РЅРµСЃ-СЃС‚Р°С‚СѓСЃ. РўСЂР°РЅСЃРїРѕСЂС‚РЅС‹Рµ РѕС€РёР±РєРё РѕР±РѕСЂР°С‡РёРІР°СЋС‚СЃСЏ РІ ApiTransportError.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any

import allure
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src import config

_UNSET = object()


class ApiTransportError(RuntimeError):
    """РЎРµС‚РµРІР°СЏ РѕС€РёР±РєР° РёР»Рё С‚Р°Р№РјР°СѓС‚ РїСЂРё РѕР±СЂР°С‰РµРЅРёРё Рє API."""


@dataclass
class ApiResponse:
    method: str
    url: str
    status_code: int
    body: Any
    text: str
    headers: dict[str, str] = field(default_factory=dict)
    elapsed_ms: float = 0.0
    request_body: Any = None

    @property
    def ok(self) -> bool:
        return 200 <= self.status_code < 300

    def __repr__(self) -> str:  # pragma: no cover - СѓРґРѕР±СЃС‚РІРѕ РѕС‚Р»Р°РґРєРё
        return f"<ApiResponse {self.method} {self.url} -> {self.status_code}>"


def _pretty(value: Any, limit: int = 12_000) -> str:
    if isinstance(value, (dict, list)):
        text = json.dumps(value, ensure_ascii=False, indent=2)
    else:
        text = str(value)
    if len(text) > limit:
        text = f"{text[:limit]}\n... <РѕР±СЂРµР·Р°РЅРѕ, РІСЃРµРіРѕ {len(text)} СЃРёРјРІРѕР»РѕРІ>"
    return text


class StudentApi:
    """РўРѕРЅРєР°СЏ РѕР±С‘СЂС‚РєР° РЅР°Рґ REST-СЌРЅРґРїРѕРёРЅС‚Р°РјРё /student."""

    def __init__(
        self,
        base_url: str = config.BASE_URL,
        timeout: float = config.TIMEOUT,
        logger: logging.Logger | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.log = logger or logging.getLogger("student_api.client")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json",
                "User-Agent": "student-api-tests/1.0 (+pytest/allure)",
            }
        )

        # РџРѕРІС‚РѕСЂСЏРµРј С‚РѕР»СЊРєРѕ РёРґРµРјРїРѕС‚РµРЅС‚РЅС‹Рµ GET РїСЂРё РєСЂР°С‚РєРѕРІСЂРµРјРµРЅРЅС‹С… СЃР±РѕСЏС… СЃРµС‚Рё/С€Р»СЋР·Р°.
        retry = Retry(
            total=2,
            connect=2,
            read=2,
            status=2,
            backoff_factor=0.2,
            status_forcelist=(502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    # ------------------------------------------------------------------ HTTP
    def _request(self, method: str, path: str, json_body: Any = _UNSET) -> ApiResponse:
        url = f"{self.base_url}{path}"
        kwargs: dict[str, Any] = {"timeout": self.timeout}
        if json_body is not _UNSET:
            kwargs["json"] = json_body

        self.log.info("HTTP %s %s", method, url)
        if json_body is not _UNSET:
            self.log.debug("РўРµР»Рѕ Р·Р°РїСЂРѕСЃР°:\n%s", _pretty(json_body))

        started = time.perf_counter()
        try:
            raw = self.session.request(method, url, **kwargs)
        except requests.RequestException as exc:
            self.log.exception("РўСЂР°РЅСЃРїРѕСЂС‚РЅР°СЏ РѕС€РёР±РєР° РїСЂРё %s %s", method, url)
            raise ApiTransportError(f"{method} {url}: {exc}") from exc
        elapsed_ms = (time.perf_counter() - started) * 1000

        try:
            body: Any = raw.json()
        except ValueError:
            body = raw.text

        self.log.info(
            "HTTP %s %s -> %s Р·Р° %.1f ms",
            method,
            url,
            raw.status_code,
            elapsed_ms,
        )
        self.log.debug("РўРµР»Рѕ РѕС‚РІРµС‚Р°:\n%s", _pretty(body))

        response = ApiResponse(
            method=method,
            url=url,
            status_code=raw.status_code,
            body=body,
            text=raw.text,
            headers=dict(raw.headers),
            elapsed_ms=elapsed_ms,
            request_body=None if json_body is _UNSET else json_body,
        )
        self._attach_to_allure(response)
        return response

    def _attach_to_allure(self, response: ApiResponse) -> None:
        """Р”СѓР±Р»РёСЂСѓРµРј Р·Р°РїСЂРѕСЃ/РѕС‚РІРµС‚ РІ Allure, С‡С‚РѕР±С‹ РѕС‚С‡С‘С‚ Р±С‹Р» СЃР°РјРѕРґРѕСЃС‚Р°С‚РѕС‡РЅС‹Рј."""

        request_payload = {
            "method": response.method,
            "url": response.url,
            "body": response.request_body,
        }
        allure.attach(
            _pretty(request_payload),
            name=f"HTTP request: {response.method} {response.url}",
            attachment_type=allure.attachment_type.JSON,
        )
        allure.attach(
            _pretty({"status_code": response.status_code, "body": response.body}),
            name=f"HTTP response: {response.status_code}",
            attachment_type=allure.attachment_type.JSON,
        )

    # --------------------------------------------------------------- Methods
    def request(self, method: str, path: str, json_body: Any = _UNSET) -> ApiResponse:
        """РџСЂРѕРёР·РІРѕР»СЊРЅС‹Р№ Р·Р°РїСЂРѕСЃ вЂ” РґР»СЏ РїСЂРѕРІРµСЂРѕРє РјРµС‚РѕРґРѕРІ Рё РЅРµСЃС‚Р°РЅРґР°СЂС‚РЅС‹С… URL."""

        return self._request(method, path, json_body)

    def list_students(self) -> ApiResponse:
        return self._request("GET", "/student")

    def create_student(self, payload: dict[str, Any]) -> ApiResponse:
        return self._request("POST", "/student", payload)

    def get_student(self, student_id: int | str) -> ApiResponse:
        return self._request("GET", f"/student/{student_id}")

    def update_student(self, student_id: int | str, payload: dict[str, Any]) -> ApiResponse:
        return self._request("PUT", f"/student/{student_id}", payload)

    def delete_student(self, student_id: int | str) -> ApiResponse:
        return self._request("DELETE", f"/student/{student_id}")

    def close(self) -> None:
        self.session.close()

