"""Ручное воспроизведение BUG-001 (несогласованность чтения после записи).

Скрипт не является частью pytest-набора: он нужен для сбора доказательств
и может запускаться отдельно:

    python scripts/reproduce_bug_001.py
"""

from __future__ import annotations

import json
import os
import sys
import time
import uuid
from typing import Any

import requests

BASE_URL = os.getenv("API_BASE_URL", "http://194.87.126.16").rstrip("/")
SESSION = requests.Session()
SESSION.headers.update({"Connection": "close", "Accept": "application/json"})


def call(method: str, path: str, payload: dict[str, Any] | None = None):
    response = SESSION.request(method, f"{BASE_URL}{path}", json=payload, timeout=20)
    try:
        body = response.json()
    except ValueError:
        body = {"raw": response.text[:200]}
    return response.status_code, body


def unique() -> str:
    return uuid.uuid4().hex[:10]


def new_student() -> dict[str, Any]:
    suffix = unique()
    return {
        "name": f"BUG001 {suffix}",
        "email": f"bug001.{suffix}@example.com",
        "phone_no": f"+7999{int(suffix[:7], 16) % 10_000_000:07d}",
        "gender": "male",
        "status": 1,
    }


def main() -> int:
    print(f"API: {BASE_URL}")
    print("BUG-001: чтение сразу после успешного POST")
    created: list[int] = []
    missing_total = 0

    for cycle in range(1, 6):
        ids = []
        for _ in range(3):
            status, body = call("POST", "/student", new_student())
            if body.get("status") != 1:
                print(f"  cycle {cycle}: POST не создал студента: {status} {body}")
                continue
            student_id = body["student"]["id"]
            ids.append(student_id)
            created.append(student_id)

        for student_id in ids:
            observed = []
            for _ in range(5):
                _, body = call("GET", f"/student/{student_id}")
                observed.append(body.get("status"))
            if any(value != 1 for value in observed):
                missing_total += 1
            print(f"  cycle {cycle}: id={student_id} GET statuses={observed}")

    print(f"  Итого студентов с провалами чтения: {missing_total}/{len(created)}")

    print("\nBUG-001: студент после успешного DELETE")
    survivors_total = 0
    for cycle in range(1, 6):
        status, body = call("POST", "/student", new_student())
        if body.get("status") != 1:
            continue
        student_id = body["student"]["id"]
        created.append(student_id)

        # Дождаться первого успешного чтения, затем удалить.
        for _ in range(20):
            _, get_body = call("GET", f"/student/{student_id}")
            if get_body.get("status") == 1:
                break
            time.sleep(0.1)

        call("DELETE", f"/student/{student_id}")
        observed = []
        for _ in range(10):
            _, get_body = call("GET", f"/student/{student_id}")
            observed.append(get_body.get("status"))
        survivors = sum(1 for value in observed if value == 1)
        survivors_total += survivors
        print(f"  cycle {cycle}: id={student_id} GET statuses после DELETE={observed}")

    print(f"  Итого успешных чтений удалённых студентов: {survivors_total}")

    print("\nCleanup...")
    for student_id in created:
        for _ in range(3):
            call("DELETE", f"/student/{student_id}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
