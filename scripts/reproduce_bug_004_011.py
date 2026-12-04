"""Воспроизведение BUG-004 … BUG-011.

    python scripts/reproduce_bug_004_011.py
"""

from __future__ import annotations

import os
import sys
import time
import uuid
from typing import Any

import requests

BASE_URL = os.getenv("API_BASE_URL", "http://194.87.126.16").rstrip("/")
SESSION = requests.Session()
SESSION.headers.update({"Accept": "application/json"})
MISSING_ID = 2_000_000_000


def call(method: str, path: str, payload: dict[str, Any] | None = None):
    response = SESSION.request(method, f"{BASE_URL}{path}", json=payload, timeout=20)
    try:
        body: Any = response.json()
    except ValueError:
        body = response.text[:300]
    return response.status_code, response.headers.get("Content-Type"), body


def show(label: str, result) -> None:
    status, content_type, body = result
    print(f"\n### {label}")
    print(f"HTTP {status}, Content-Type: {content_type}")
    print(body)


def create_and_cleanup(label: str, payload: dict[str, Any]) -> None:
    result = call("POST", "/student", payload)
    show(label, result)
    _, _, body = result
    if isinstance(body, dict) and body.get("status") == 1:
        student_id = body.get("student", {}).get("id")
        if student_id:
            for _ in range(3):
                call("DELETE", f"/student/{student_id}")


def uniq() -> str:
    return uuid.uuid4().hex[:10]


def student(**overrides: Any) -> dict[str, Any]:
    suffix = uniq()
    payload = {
        "name": f"BUG4 {suffix}",
        "email": f"bug4.{suffix}@example.com",
        "phone_no": f"+7999{int(suffix[:7], 16) % 10_000_000:07d}",
        "gender": "male",
        "status": 1,
    }
    payload.update(overrides)
    return payload


def main() -> int:
    print(f"API: {BASE_URL}")

    show("BUG-004: GET несуществующего студента", call("GET", f"/student/{MISSING_ID}"))
    show(
        "BUG-005: PUT несуществующего студента",
        call(
            "PUT",
            f"/student/{MISSING_ID}",
            {"name": "No Such", "email": "no.such@example.com", "gender": "male", "status": 1},
        ),
    )
    show("BUG-006: DELETE несуществующего студента", call("DELETE", f"/student/{MISSING_ID}"))
    show("BUG-006: повторный DELETE", call("DELETE", f"/student/{MISSING_ID}"))

    missing = student()
    missing.pop("email")
    create_and_cleanup("BUG-010: POST без обязательного email", missing)
    create_and_cleanup("BUG-007: POST с email='not-an-email'", student(email="not-an-email"))
    create_and_cleanup("BUG-007: POST с phone_no='abc'", student(phone_no="abc"))
    create_and_cleanup("BUG-008: POST с name='   '", student(name="   "))
    create_and_cleanup("BUG-009: POST с email=null", student(email=None))

    created_status, _, created = call("POST", "/student", student())
    student_id = created["student"]["id"] if isinstance(created, dict) and created.get("status") == 1 else None
    if student_id:
        for _ in range(30):
            _, _, current = call("GET", f"/student/{student_id}")
            if isinstance(current, dict) and current.get("status") == 1:
                break
            time.sleep(0.2)
        show(
            "BUG-009: PUT с name=null",
            call(
                "PUT",
                f"/student/{student_id}",
                {"name": None, "email": f"null.{uniq()}@example.com", "gender": "male", "status": 1},
            ),
        )
        for _ in range(3):
            call("DELETE", f"/student/{student_id}")

    show("BUG-011: GET /student/abc", call("GET", "/student/abc"))
    show("BUG-011: DELETE /student/abc", call("DELETE", "/student/abc"))

    return 0


if __name__ == "__main__":
    sys.exit(main())
