# Evidence

Логи воспроизведения дефектов и итоги прогона.

| Файл | Назначение |
|---|---|
| `bug-001-reproduction.log` | BUG-001: чтение после POST и DELETE, 10/15 и 16/50 провалов |
| `bug-002-reproduction.log` | BUG-002: PUT с `gender: female`, 30/30 GET вернули `male` |
| `bug-004-011-reproduction.log` | BUG-004 … BUG-011: коды, тела и Content-Type ответов |
| `final-run-summary.txt` | Итоги финального прогона pytest и Allure |

Логи получены скриптами `scripts/reproduce_bug_*.py` на живом API 2026-12-04.
