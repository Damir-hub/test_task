# Bug reports — Students API

**Объект тестирования:** `http://194.87.126.16` — Students API (Swagger/Flasgger 0.9.7.1)
**Документация:** <http://194.87.126.16/apidocs>
**Дата тестирования:** 2026-12-04
**Тестовый набор:** `student-api-tests` (pytest + requests + allure-pytest)
**Всего дефектов:** 11 (1 Critical, 5 High, 4 Medium, 1 Low)

## Сводная таблица

| ID | Severity | Priority | Заголовок | Затронутые методы | Статус |
|---|---|---|---|---|---|
| [BUG-001](#bug-001) | Critical | P0 | Рассинхронизация данных: POST/DELETE не видны последующим чтениям | GET, POST, DELETE | Open |
| [BUG-002](#bug-002) | High | P1 | PUT не сохраняет `gender` и не гарантирует применение изменений | PUT, GET | Open |
| [BUG-003](#bug-003) | Medium | P2 | PUT возвращает `status` строкой; GET может вернуть `status: 0` с объектом `student` | PUT, GET | Open |
| [BUG-004](#bug-004) | High | P1 | GET несуществующего студента возвращает HTTP 200 вместо 404 | GET | Open |
| [BUG-005](#bug-005) | High | P1 | PUT несуществующего студента возвращает HTTP 200 вместо 404 | PUT | Open |
| [BUG-006](#bug-006) | Medium | P2 | DELETE несуществующего/удалённого студента сообщает об успехе | DELETE | Open |
| [BUG-007](#bug-007) | High | P1 | Нет валидации `email` и `phone_no` | POST | Open |
| [BUG-008](#bug-008) | Medium | P2 | `name`, состоящий только из пробелов, принимается | POST | Open |
| [BUG-009](#bug-009) | High | P1 | Обязательные поля принимают `null` | POST, PUT | Open |
| [BUG-010](#bug-010) | Medium | P2 | Ошибки валидации возвращаются с HTTP 200 | POST, PUT | Open |
| [BUG-011](#bug-011) | Low | P3 | 404 для нечислового ID возвращается HTML, а не JSON | GET, DELETE | Open |

---

<a id="bug-001"></a>
## BUG-001. Рассинхронизация данных: POST/DELETE не видны последующим чтениям

| Поле | Значение |
|---|---|
| **ID** | BUG-001 |
| **Severity** | Critical |
| **Priority** | P0 |
| **Компонент** | `GET /student`, `GET /student/{id}`, `POST /student`, `DELETE /student/{id}` |
| **Окружение** | `http://194.87.126.16`, nginx/1.24.0 (Ubuntu), Python 3.12, pytest 9.2.0 |
| **Статус** | Open |
| **Автотесты** | `tests/test_consistency.py::test_created_students_are_immediately_readable`, `tests/test_consistency.py::test_created_students_appear_in_list` |
| **Ручное воспроизведение** | `python scripts/reproduce_bug_001.py` → `docs/evidence/bug-001-reproduction.log` |

### Краткое описание
После успешного `POST /student` (HTTP 200, `status: 1`) один и тот же студент может быть найден одним `GET /student/{id}` и не найден следующим. Список `GET /student` также может не содержать только что созданную запись. После успешного `DELETE` часть последующих `GET` продолжает возвращать удалённого студента.

### Шаги воспроизведения
1. Отправить `POST /student` с уникальными валидными данными.
2. Убедиться, что ответ содержит `status: 1` и `student.id` (например, `2216`).
3. Выполнить 5–10 последовательных `GET /student/{id}`.
4. Отдельно: создать студента, дождаться первого успешного чтения, отправить `DELETE`, затем выполнить 10 `GET /student/{id}`.

### Ожидаемый результат
* Сразу после успешного создания все чтения возвращают студента (`status: 1`).
* Созданный студент присутствует в `GET /student`.
* После успешного удаления все чтения возвращают `status: 0` / HTTP 404.

### Фактический результат
Ответы чередуются: `status: 1` и `{"message": "Student not found", "status": 0}`. В одном запуске 10 из 15 созданных студентов были недоступны хотя бы в одном из 5 чтений. После `DELETE` 16 из 50 чтений вернули удалённых студентов.

Фрагмент `docs/evidence/bug-001-reproduction.log`:

```text
BUG-001: чтение сразу после успешного POST
  cycle 1: id=2202 GET statuses=[1, 0, 1, 1, 0]
  cycle 1: id=2203 GET statuses=[1, 0, 0, 1, 0]
  cycle 2: id=2206 GET statuses=[0, 1, 0, 0, 1]
  ...
  Итого студентов с провалами чтения: 10/15

BUG-001: студент после успешного DELETE
  cycle 1: id=2216 GET statuses после DELETE=[0, 1, 0, 1, 0, 1, 0, 1, 0, 0]
  cycle 2: id=2217 GET statuses после DELETE=[0, 0, 1, 0, 0, 1, 0, 0, 1, 0]
  ...
  Итого успешных чтений удалённых студентов: 16
```

Пример ответа `GET /student/2216` после успешного `DELETE`:

```json
{"status": 1, "student": {"id": 2216, "name": "BUG001 ...", "email": "...", "phone_no": "...", "gender": "male", "status": 1}}
```

### Влияние
Клиент не может надёжно прочитать созданного/обновлённого студента, а удалённые записи могут оставаться видимыми. Это блокирует сценарии регистрации, редактирования и удаления, приводит к дублям и «фантомным» записям. Дефект критичен для любого сценария, где запись и чтение выполняются разными запросами.

### Вероятная причина
Наблюдаемая картина соответствует нескольким независимым узлам/кэшам за nginx: запись применяется не на всех узлах, а чтение балансируется между ними. Требуется проверить конфигурацию upstream, общий storage и инвалидацию кэша.

### Рекомендация
* Использовать общее хранилище (одна БД) и читать только из него.
* Либо обеспечить read-your-writes: sticky-сессии, синхронная репликация, инвалидация кэша после POST/PUT/DELETE.
* После записи возвращать `Location`/ресурс и гарантировать его чтение.

---

<a id="bug-002"></a>
## BUG-002. PUT не сохраняет `gender` и не гарантирует применение изменений

| Поле | Значение |
|---|---|
| **ID** | BUG-002 |
| **Severity** | High |
| **Priority** | P1 |
| **Компонент** | `PUT /student/{id}`, `GET /student/{id}` |
| **Окружение** | `http://194.87.126.16` |
| **Статус** | Open |
| **Автотесты** | `tests/test_consistency.py::test_updated_gender_is_persisted`, `tests/test_consistency.py::test_updated_name_is_visible_in_all_reads` |
| **Ручное воспроизведение** | `python scripts/reproduce_bug_002.py` → `docs/evidence/bug-002-reproduction.log` |

### Краткое описание
`PUT /student/{id}` отвечает `status: 1` и возвращает объект с новыми `name`, `email`, `gender`, `status`. Однако последующие `GET` либо возвращают старые данные, либо применяют только часть изменений: `name`/`email`/`status` обновляются, а `gender` остаётся прежним.

### Шаги воспроизведения
1. Создать студента с `gender: "male"`.
2. Дождаться успешного `GET`.
3. Отправить `PUT` с `gender: "female"`, `status: 0`, новыми `name` и `email`.
4. Убедиться, что ответ PUT содержит `gender: "female"` и `status: 1`.
5. Выполнить 30 `GET /student/{id}`.

### Ожидаемый результат
Все последующие чтения возвращают `gender: "female"` и новые `name`, `email`, `status`.

### Фактический результат
В ответе PUT: `gender: "female"`, `status: "0"`.
В 30 последующих GET: 21 ответ — старые данные (`name`, `email`, `gender: "male"`, `status: 1`), 9 ответов — новые `name`/`email`/`status: 0`, но **во всех 30** `gender: "male"`. Ни одного ответа с `gender: "female"` нет.

```text
PUT /student/{id}: {'message': 'Student updated successfully', 'status': 1,
  'student': {'email': 'bug002.updated...@example.com', 'gender': 'female',
              'name': 'BUG002 Updated ...', 'status': '0'}}

Состояния GET после PUT (30 запросов):
  21 x {"email": "bug002...@example.com", "gender": "male", ... "status": 1}
   9 x {"email": "bug002.updated...@example.com", "gender": "male", ... "status": 0}

Записей с gender != female: 30 из 30
```

### Влияние
Пользователь не может изменить пол; интерфейс после сохранения показывает одно значение, а после перезагрузки — другое. Обновление остальных полей также не гарантировано между запросами.

### Рекомендация
* Включить `gender` в SQL-обновление и проверить маппинг полей.
* Не подтверждать успех до фиксации транзакции.
* После PUT читать данные из того же хранилища, куда выполнена запись (см. BUG-001).

---

<a id="bug-003"></a>
## BUG-003. PUT возвращает `status` строкой; GET может вернуть `status: 0` с объектом `student`

| Поле | Значение |
|---|---|
| **ID** | BUG-003 |
| **Severity** | Medium |
| **Priority** | P2 |
| **Компонент** | `PUT /student/{id}`, `GET /student/{id}` |
| **Статус** | Open |
| **Автотест** | `tests/test_students_crud.py::test_update_student_response_status_is_integer` |

### Шаги воспроизведения
1. Создать студента.
2. Отправить `PUT` с `status: 0`.
3. Сравнить тип `student.status` в ответе PUT и в ответе GET.
4. Отправить несколько `GET` и поискать противоречивое тело.

### Ожидаемый результат
Согласно Swagger-схеме `Student.status` — `integer` (enum `[0, 1]`). В любом ответе `status` должен быть числом. Ответ с `status: 0` не должен содержать объект `student`.

### Фактический результат
В ответе PUT: `"status": "0"` (строка). В ответе GET: `"status": 0` (число). Также наблюдался ответ вида:

```json
{"status": 0, "student": {"id": 2058, "name": "SessUpd ...", "gender": "male", "status": 0}}
```

### Влияние
Строгая типизация/десериализация на клиенте может падать или трактовать `"0"` как истину. Противоречивый `status: 0` + `student` ломает обработку ошибок.

### Рекомендация
Приводить `status` к int в сериализаторе; не возвращать `student` при `status: 0`; покрыть контракт схемотестами.

---

<a id="bug-004"></a>
## BUG-004. GET несуществующего студента возвращает HTTP 200 вместо 404

| Поле | Значение |
|---|---|
| **ID** | BUG-004 |
| **Severity** | High |
| **Priority** | P1 |
| **Компонент** | `GET /student/{id}` |
| **Статус** | Open |
| **Автотест** | `tests/test_students_negative.py::test_get_nonexistent_student_returns_404` |

### Шаги
1. Отправить `GET /student/999999` (или `GET /student/2000000000`).

### Ожидаемый результат
HTTP `404 Not Found`, JSON с ошибкой.

### Фактический результат
HTTP `200 OK`:

```json
{"message": "Student not found", "status": 0}
```

### Влияние
Клиенты, кэши и мониторинг воспринимают отсутствие ресурса как успешный ответ; ошибка не логируется как 4xx; невозможно отличить «нет данных» от «запрос выполнен».

### Рекомендация
Возвращать `404` для отсутствующего ID; сохранить `status: 0` для обратной совместимости тела.

---

<a id="bug-005"></a>
## BUG-005. PUT несуществующего студента возвращает HTTP 200 вместо 404

| Поле | Значение |
|---|---|
| **ID** | BUG-005 |
| **Severity** | High |
| **Priority** | P1 |
| **Компонент** | `PUT /student/{id}` |
| **Статус** | Open |
| **Автотест** | `tests/test_students_negative.py::test_update_nonexistent_student_returns_404` |

### Шаги
1. Отправить `PUT /student/999999` с валидным телом.

### Ожидаемый результат
HTTP `404 Not Found`.

### Фактический результат
HTTP `200 OK`:

```json
{"message": "Student not found, student not updated", "status": 0}
```

### Влияние
Аналогично BUG-004: клиент считает операцию успешной по HTTP-коду, хотя обновление не выполнено.

### Рекомендация
Возвращать `404`; для отсутствующего ресурса не использовать `200`.

---

<a id="bug-006"></a>
## BUG-006. DELETE несуществующего/удалённого студента сообщает об успехе

| Поле | Значение |
|---|---|
| **ID** | BUG-006 |
| **Severity** | Medium |
| **Priority** | P2 |
| **Компонент** | `DELETE /student/{id}` |
| **Статус** | Open |
| **Автотесты** | `tests/test_students_negative.py::test_delete_nonexistent_student_returns_404`, `tests/test_students_negative.py::test_delete_student_twice_returns_404` |

### Шаги
1. Отправить `DELETE /student/999999`.
2. Отдельно: создать студента, удалить его, затем отправить `DELETE` повторно.

### Ожидаемый результат
HTTP `404 Not Found` (ресурс отсутствует).

### Фактический результат
В обоих случаях HTTP `200 OK`:

```json
{"message": "Student deleted successfully", "status": 1}
```

### Влияние
Клиент не узнаёт, что удаление не изменило состояние; повторные операции маскируют ошибки и затрудняют аудит.

### Рекомендация
Проверять существование записи перед удалением; возвращать `404`, если её нет. `204` допустим для успешного удаления.

---

<a id="bug-007"></a>
## BUG-007. Нет валидации `email` и `phone_no`

| Поле | Значение |
|---|---|
| **ID** | BUG-007 |
| **Severity** | High |
| **Priority** | P1 |
| **Компонент** | `POST /student` |
| **Статус** | Open |
| **Автотесты** | `tests/test_students_validation.py::test_create_rejects_invalid_email`, `tests/test_students_validation.py::test_create_rejects_invalid_phone` |

### Шаги
1. Отправить `POST /student` с `email: "not-an-email"`, затем с `email: ""`, затем с `email: "user@"`.
2. Отправить `POST /student` с `phone_no: "abc"`, `"12"`, `"phone"`.

### Ожидаемый результат
HTTP `400` / `status: 0`; запись не создаётся. Схема Swagger объявляет `email` с `format: email` и обязательным, `phone_no` — обязательным.

### Фактический результат
Все значения принимаются, студенты создаются с `status: 1`:

```json
{"message": "Student created successfully", "status": 1,
 "student": {"id": 2046, "email": "not-an-email", "phone_no": "+7999...", ...}}
{"message": "Student created successfully", "status": 1,
 "student": {"id": 2048, "email": "probe_...@example.com", "phone_no": "abc", ...}}
```

> В `info.description` документации указано: «валидация полей email, phone_no, name не предусмотрена». Это подтверждает известное ограничение, но не отменяет несоответствие контракту `format: email` и риск для данных.

### Влияние
В БД попадают недоставляемые email и некорректные телефоны; ломаются уведомления, поиск, интеграции и отчёты.

### Рекомендация
Валидировать `email` и `phone_no` на уровне API (400) и БД; добавить тесты граничных значений.

---

<a id="bug-008"></a>
## BUG-008. `name`, состоящий только из пробелов, принимается

| Поле | Значение |
|---|---|
| **ID** | BUG-008 |
| **Severity** | Medium |
| **Priority** | P2 |
| **Компонент** | `POST /student` |
| **Статус** | Open |
| **Автотест** | `tests/test_students_validation.py::test_create_rejects_whitespace_only_name` |

### Шаги
1. Отправить `POST /student` с `name: "   "` и уникальными остальными полями.

### Ожидаемый результат
HTTP `400` / `status: 0`: имя обязательно и не должно быть пустым после `trim()`.

### Фактический результат
HTTP `200`, `status: 1`, создан студент с `name: "   "` (id `2050`).

### Влияние
В списках и отчётах появляются безымянные записи; невозможно отобразить/идентифицировать студента.

### Рекомендация
Trim + проверка на непустоту; отклонять `null`, `""`, строки из пробелов.

---

<a id="bug-009"></a>
## BUG-009. Обязательные поля принимают `null`

| Поле | Значение |
|---|---|
| **ID** | BUG-009 |
| **Severity** | High |
| **Priority** | P1 |
| **Компонент** | `POST /student`, `PUT /student/{id}` |
| **Статус** | Open |
| **Автотесты** | `tests/test_students_validation.py::test_create_rejects_null_email`, `tests/test_students_validation.py::test_update_rejects_null_name` |

### Шаги
1. `POST /student` с `email: null`.
2. `PUT /student/{id}` с `name: null`.

### Ожидаемый результат
HTTP `400` / `status: 0`: `email` и `name` обязательны и не могут быть `null`.

### Фактический результат
Обе операции успешны:

```json
POST: {"message": "Student created successfully", "status": 1,
       "student": {"id": 2054, "email": null, ...}}

PUT:  {"message": "Student updated successfully", "status": 1,
       "student": {"id": 2060, "name": null, ...}}
```

### Влияние
Нарушение схемы `Student`, падения клиентов при обращении к `student.email`/`student.name`, повреждение данных.

### Рекомендация
Проверять `null` для всех `required`-полей; запретить `NULL` на уровне БД.

---

<a id="bug-010"></a>
## BUG-010. Ошибки валидации возвращаются с HTTP 200

| Поле | Значение |
|---|---|
| **ID** | BUG-010 |
| **Severity** | Medium |
| **Priority** | P2 |
| **Компонент** | `POST /student`, `PUT /student/{id}` |
| **Статус** | Open |
| **Автотест** | `tests/test_students_validation.py::test_validation_error_uses_http_400` |

### Шаги
1. `POST /student` без обязательного `email`.
2. `POST /student` с `gender: "other"`.
3. `PUT /student/{id}` без обязательного поля.

### Ожидаемый результат
HTTP `400 Bad Request` для ошибок валидации.

### Фактический результат
Во всех случаях HTTP `200 OK`:

```json
{"message": "Wrong JSON, student not created", "status": 0}
{"message": "Wrong gender, student not created", "status": 0}
{"message": "Wrong JSON, student not updated", "status": 0}
```

### Влияние
HTTP-клиенты, прокси и системы мониторинга не распознают ошибку; retry-политики и алерты не срабатывают. Ошибки валидации смешиваются с успешными ответами.

### Рекомендация
Возвращать `400` (и `404` для отсутствующих ресурсов). Тело может сохранять `status: 0` для совместимости.

---

<a id="bug-011"></a>
## BUG-011. 404 для нечислового ID возвращается HTML, а не JSON

| Поле | Значение |
|---|---|
| **ID** | BUG-011 |
| **Severity** | Low |
| **Priority** | P3 |
| **Компонент** | `GET /student/{id}`, `DELETE /student/{id}` |
| **Статус** | Open |
| **Ручное воспроизведение** | `GET /student/abc`, `DELETE /student/abc` |

### Шаги
1. Отправить `GET /student/abc` или `DELETE /student/abc`.

### Ожидаемый результат
HTTP `404` с `Content-Type: application/json` и телом в едином формате ошибки (`status`, `message`).

### Фактический результат
HTTP `404` с `Content-Type: text/html` и стандартной HTML-страницей Flask:

```html
<!doctype html>
<html lang=en>
<title>404 Not Found</title>
<h1>Not Found</h1>
<p>The requested URL was not found on the server...</p>
```

### Влияние
Клиент, ожидающий JSON, падает при парсинге; формат ошибок непоследователен.

### Рекомендация
Добавить JSON-обработчик 404/405 для API-маршрутов.

---

## Примечания

* Дефекты BUG-001 и BUG-002 нестабильны по времени: API отвечает с нескольких узлов, поэтому один и тот же сценарий может дать разный результат. В отчёте приведены воспроизведения с фиксацией ID и ответов.
* `docs/evidence/bug-004-011-reproduction.log` — единый лог воспроизведения BUG-004 … BUG-011.
* Автотесты известных дефектов помечены `@pytest.mark.xfail`, чтобы обычный прогон оставался зелёным. Посмотреть реальные падения: `pytest --runxfail -m bug`.
* Тесты, подтверждающие корректное поведение (валидация `gender`/`status`, 405, 404 для malformed ID), проходят.
