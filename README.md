# Students API — тестовый фреймворк

**Репозиторий:** <https://github.com/Damir-hub/test_task>

Автоматизированные тесты для учебного **Students API** (`http://194.87.126.16`), построенные на `pytest + requests + allure-pytest`.

Покрыты все CRUD-операции со студентами: `GET`, `POST`, `PUT`, `DELETE`. Прогон формирует `allure-results`, из которых собирается HTML-отчёт Allure. Каждый тест состоит из шагов, а в attachments каждого теста прикладывается полный лог.

## Содержание

- [Стек](#стек)
- [Быстрый старт](#быстрый-старт)
- [Запуск тестов](#запуск-тестов)
- [Allure-отчёт](#allure-отчёт)
- [Структура проекта](#структура-проекта)
- [Покрытие](#покрытие)
- [Известные дефекты](#известные-дефекты)
- [Особенности реализации](#особенности-реализации)
- [CI](#ci)

## Стек

| Компонент | Версия / назначение |
|---|---|
| Python | 3.12+ |
| pytest | 9.2.0 |
| requests | 2.34.2 |
| allure-pytest | 2.16.2 |
| Allure Report | 2.x (Java 17+) |

## Быстрый старт

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
pytest
```

По умолчанию используется `http://194.87.126.16`. Адрес можно переопределить:

```bash
# Windows PowerShell
$env:API_BASE_URL = "http://194.87.126.16"
# Linux/macOS
export API_BASE_URL="http://194.87.126.16"
```

Дополнительные параметры — в `.env.example` (`API_TIMEOUT`, `API_POLL_ATTEMPTS`, `API_POLL_INTERVAL`).

## Запуск тестов

```bash
# Весь набор
pytest

# Только smoke
pytest -m smoke

# Только проверки согласованности
pytest -m consistency

# Показать реальные падения известных дефектов (без xfail)
pytest --runxfail -m bug --alluredir=allure-results-bugs --clean-alluredir
```

PowerShell-обёртка сама запускает pytest и собирает отчёт:

```powershell
.\scripts\run_tests.ps1
.\scripts\run_tests.ps1 -StrictBugs   # только дефекты, без xfail
.\scripts\run_tests.ps1 -SkipReport   # только тесты
```

Если политика запуска блокирует `.ps1`:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_tests.ps1
```

Текущий результат на живом API: **27 passed, 19 xfailed, 0 failed** (46 тестов). `xfail` — это подтверждённые дефекты API, описанные в [BUGS.md](BUGS.md); они не скрываются, а помечаются reason с номером бага.

### Два отчёта: приёмочный и дефектный

```bash
# 1. Основной прогон: 27 passed + 19 xfailed
pytest

# 2. Только известные дефекты, без xfail: 19 failed
pytest --runxfail -m bug --alluredir=allure-results-bugs --clean-alluredir
```

Первый отчёт (`allure-report`) показывает, что набор стабилен и не падает из-за известных багов. Второй (`allure-report-bugs`) — доказательная база: 19 падений, каждое привязано к BUG-ID в reason и содержит шаги/лог.

## Allure-отчёт

Установите [Allure CLI 2.x](https://allurereport.org/docs/install/) и Java 17+.

```bash
# Сгенерировать HTML-отчёт
allure generate allure-results -o allure-report --clean

# Открыть интерактивный отчёт
allure serve allure-results
```

В PowerShell:

```powershell
.\scripts\generate_report.ps1
```

Скрипт ищет Allure и Java в `PATH`, затем в `tools/allure` и `tools/jre`. Готовый отчёт: `allure-report/index.html`.

Что есть в отчёте:

* `Epic` / `Feature` / `Story` / `Severity` для каждой проверки.
* Пошаговые сценарии (`allure.step`) с вложенными HTTP-запросами и ответами.
* Вложение **`log`** с полным логом теста (DEBUG: запросы, ответы, retry, cleanup).
* `environment.properties`: URL API, версия Python, платформа, время запуска.
* `categories.json`: категории для дефектов продукта и тестов.

## Структура проекта

```text
student-api-tests/
├── .github/workflows/tests.yml   # CI: pytest + artifacts
├── src/
│   ├── api_client.py             # HTTP-клиент, логирование, Allure-attachments
│   ├── assertions.py             # проверки контракта и схемы Student
│   ├── config.py                 # настройки из переменных окружения
│   ├── data.py                   # генерация уникальных тестовых данных
│   └── utils.py                  # retry/ожидание
├── tests/
│   ├── conftest.py               # фикстуры, лог в Allure, environment
│   ├── test_students_crud.py     # позитивные CRUD-сценарии
│   ├── test_students_negative.py # 404/405, несуществующие ID
│   ├── test_students_validation.py # валидация POST/PUT
│   └── test_consistency.py       # read-after-write, согласованность
├── scripts/
│   ├── run_tests.ps1
│   ├── generate_report.ps1
│   ├── run_tests.sh
│   ├── reproduce_bug_001.py
│   └── reproduce_bug_002.py
├── docs/evidence/                # логи воспроизведения дефектов
├── BUGS.md                       # bug-репорты
├── pytest.ini
├── requirements.txt
├── Makefile
└── README.md
```

## Покрытие

| Метод | Что проверяется |
|---|---|
| `GET /student` | HTTP 200, `status: 1`, непустой список, уникальность ID, обязательные поля |
| `GET /student/{id}` | чтение существующего студента, соответствие ID и схеме; 404 для malformed ID |
| `POST /student` | создание, echo полей, integer `id`, игнорирование неизвестного поля; отказ при missing/empty/invalid `gender`/`status` |
| `PUT /student/{id}` | обновление и echo новых значений; отказ при missing/empty/invalid `gender`/`status`/`null name`; схема ответа |
| `DELETE /student/{id}` | успешное удаление; поведение для несуществующего и повторного удаления |
| Ошибки | 404/405, единый формат ошибок, HTTP-коды валидации |
| Согласованность | POST → GET, POST → список, PUT → GET, сохранение `gender` |

## Известные дефекты

Полные bug-репорты — в [BUGS.md](BUGS.md).

| ID | Severity | Кратко |
|---|---|---|
| [BUG-001](BUGS.md#bug-001) | Critical | POST/DELETE не видны последующим чтениям: ответы разных узлов противоречат друг другу |
| [BUG-002](BUGS.md#bug-002) | High | PUT не сохраняет `gender`, остальные изменения видны не во всех чтениях |
| [BUG-003](BUGS.md#bug-003) | Medium | PUT возвращает `status` строкой; GET может вернуть `status: 0` с объектом `student` |
| [BUG-004](BUGS.md#bug-004) | High | GET несуществующего ID → HTTP 200 |
| [BUG-005](BUGS.md#bug-005) | High | PUT несуществующего ID → HTTP 200 |
| [BUG-006](BUGS.md#bug-006) | Medium | DELETE несуществующего/удалённого ID → HTTP 200 + `status: 1` |
| [BUG-007](BUGS.md#bug-007) | High | Нет валидации `email` и `phone_no` |
| [BUG-008](BUGS.md#bug-008) | Medium | `name` из пробелов принимается |
| [BUG-009](BUGS.md#bug-009) | High | Обязательные поля принимают `null` |
| [BUG-010](BUGS.md#bug-010) | Medium | Ошибки валидации → HTTP 200 |
| [BUG-011](BUGS.md#bug-011) | Low | 404 для `abc` → HTML вместо JSON |

## Особенности реализации

* **Уникальные данные.** Каждый тест генерирует уникальные `name`, `email`, `phone_no`, чтобы не конфликтовать с общим набором данных и ограничением уникальности `name + phone_no`.
* **Cleanup.** Фикстура `student_factory` пытается удалить созданных студентов даже при падении теста (3 попытки, так как API обслуживается несколькими узлами).
* **Retry только там, где это оправдано.** Позитивные тесты, которым нужно «дождаться» видимости записи, используют `retry_until`; тесты согласованности, наоборот, проверяют немедленное чтение и потому фиксируют дефект.
* **xfail вместо сокрытия.** Тесты дефектов помечены `@pytest.mark.xfail(strict=False)` с номером бага в reason. `pytest --runxfail -m bug` показывает реальные падения.
* **Логи.** На каждый тест создаётся `logs/<nodeid>.log`; в teardown он прикладывается в Allure как `log`, поэтому attachment есть и у упавших, и у skipped/xfailed тестов.

## CI

`.github/workflows/tests.yml` запускает тесты на Python 3.12 при push/PR и вручную, а также выкладывает `allure-results` и `logs` артефактами. Для сборки HTML в CI можно использовать Allure CLI или скачать артефакт и выполнить `allure serve allure-results` локально.
