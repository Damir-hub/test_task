"""Ручное воспроизведение BUG-002 (PUT не сохраняет gender) и BUG-003.

    python scripts/reproduce_bug_002.py
"""

from __future__ import annotations

import json
import os
import sys
import time
import uuid
from collections import Counter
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


def main() -> int:
    suffix = unique()
    create_payload = {
        "name": f"BUG002 {suffix}",
        "email": f"bug002.{suffix}@example.com",
        "phone_no": f"+7999{int(suffix[:7], 16) % 10_000_000:07d}",
        "gender": "male",
        "status": 1,
    }
    print(f"API: {BASE_URL}")
    status, created = call("POST", "/student", create_payload)
    print("POST /student:", status, created)
    if created.get("status") != 1:
        return 2

    student_id = created["student"]["id"]

    found_initial = None
    for _ in range(30):
        _, body = call("GET", f"/student/{student_id}")
        if body.get("status") == 1:
            found_initial = body["student"]
            break
        time.sleep(0.2)
    if not found_initial:
        print("Не удалось прочитать созданного студента; BUG-001 также воспроизведён.")
        return 2
    print(f"Студент id={student_id} найден: {found_initial}")

    update = {
        "name": f"BUG002 Updated {suffix}",
        "email": f"bug002.updated.{suffix}@example.com",
        "gender": "female",
        "status": 0,
    }
    put_body = None
    for _ in range(20):
        _, put_body = call("PUT", f"/student/{student_id}", update)
        if put_body.get("status") == 1:
            break
        time.sleep(0.2)
    print("PUT /student/{id}:", put_body)
    print("Тип status в ответе PUT:", type(put_body.get("student", {}).get("status")).__name__)

    time.sleep(0.5)
    states: Counter[str] = Counter()
    found = []
    for _ in range(30):
        _, get_body = call("GET", f"/student/{student_id}")
        student_body = get_body.get("student")
        states[json.dumps(student_body, ensure_ascii=False, sort_keys=True)] += 1
        if student_body:
            found.append(student_body)

    print("\nСостояния GET после PUT (30 запросов):")
    for state, count in states.most_common():
        print(f"  {count:2d} x {state}")

    wrong_gender = [item for item in found if item.get("gender") != "female"]
    print(f"\nЗаписей с gender != female: {len(wrong_gender)} из {len(found)}")
    print("BUG-002 воспроизведён" if wrong_gender else "BUG-002 не воспроизведён в этом запуске")
    print("BUG-003: тип status в GET:", sorted({type(item.get("status")).__name__ for item in found}))

    for _ in range(3):
        call("DELETE", f"/student/{student_id}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
