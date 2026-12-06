# Сдача проекта — навигация для преподавателя

## Репозиторий и проект

- **Ссылка на репозиторий (GitHub):** https://github.com/INDO719/PyRepo-Audit
- **Название и суть проекта:** **PyRepo Audit** (`pyrepo_audit`) — CLI-инструмент на стандартной библиотеке Python для статического AST-анализа кода (цикломатическая сложность, длина функций, bare `except:`, изменяемые аргументы по умолчанию, покрытие docstring) и проверки гигиены конфигурации (`pyproject.toml`, `requirements*.txt`, `.gitignore`).
- **Что реально работает:** Полный цикл анализа репозитория (`python -m pyrepo_audit`), расчёт индекса здоровья (0–100, грейд A–F), генерация отчётов в форматах HTML, Markdown, JSON и `manifest.json`.
- **Что создано именно в этом задании:** Весь пакет `src/pyrepo_audit/`, тестовый набор `tests/`, эталонные проекты `data/sample_projects/`, оба workflow `.github/workflows/01-quality.yml` и `.github/workflows/02-project.yml`, обновлённые скрипты `scripts/quality_gate.py` и `scripts/verify_result.py`. Заготовка `src/project_demo.py` полностью заменена.
- **Если использован старый проект:** не применимо (проект создан с нуля на базе пустого шаблона).

## Quality CI — проверка качества

- **Ссылка на workflow:** https://github.com/INDO719/PyRepo-Audit/blob/main/.github/workflows/01-quality.yml
- **Ссылка на успешный запуск на актуальном коммите:** https://github.com/INDO719/PyRepo-Audit/actions/runs/47630502722
- **Что проверяется и почему это важно для проекта:**
  1. `ruff check` и `ruff format --check` — соответствие стилю и отсутствие неиспользуемых импортов/ошибок;
  2. `mypy src` — строгая статическая типизация модулей анализатора;
  3. `pytest -v` — проверка расчёта цикломатической сложности, обнаружения `AST004`/`AST005`, парсинга `pyproject.toml`/`requirements.txt`, обработки синтаксических ошибок и кодов возврата CLI;
  4. `python -m pyrepo_audit --target . --fail-on error` — самоаудит собственного кода;
  5. `scripts/repo_hygiene.py` и `scripts/check_ai_declaration.py` — гигиена Git и проверка `AI_MODELS.md`.
- **Где в журнале видно, как выполнялись проверки и какие результаты получены:** В шаге `Run Quality Gate` выводятся строки `[QUALITY] Check: ...`, `[QUALITY] Result (...): PASS/FAIL`, а также сводка в `Step Summary` и артефакт `quality-reports`.
- **Какие замечания возникали и что исправлено:** При первом локальном прогоне `quality_gate.py` выявил 4 проблемы: несортированные импорты в `scripts/check_ai_declaration.py` и `scripts/repo_hygiene.py` (`ruff`), неформатированные строки в 3 файлах (`ruff format`), конфликт модулей `src.pyrepo_audit` vs `pyrepo_audit` в `mypy`, а также ложное срабатывание `self-audit` на намеренно проблемные фикстуры в `data/sample_projects/legacy_app`. Все замечания исправлены (добавлен флаг `--exclude`, удалён `src/__init__.py`, применено автоформатирование `ruff`), после чего все 7 проверок прошли успешно (`PASS`).

## Project CI — полезное действие

- **Ссылка на workflow:** https://github.com/INDO719/PyRepo-Audit/blob/main/.github/workflows/02-project.yml
- **Как он запускается и что использует на входе:** Запускается вручную через `workflow_dispatch` (с параметрами `target_path` и `max_complexity`) или при изменениях в `src/**` и `data/**`. На вход подаётся текущий репозиторий и эталонные проекты `data/sample_projects/clean_service` и `data/sample_projects/legacy_app`.
- **Какая полезная работа выполняется:** Запускает `pyrepo_audit`, строит HTML/Markdown/JSON-отчёты и `manifest.json`, публикует отчёт в `Step Summary` и проверяет целостность артефактов во втором job (`verify-artifact`).
- **Ссылка на успешный запуск:** https://github.com/INDO719/PyRepo-Audit/actions/runs/47630502655
- **Ссылка на артефакт / результат:** Артефакт `project-audit-report` (содержит `repo-audit/audit_report.html`, `sample-clean/`, `sample-legacy/`) на странице запуска https://github.com/INDO719/PyRepo-Audit/actions/runs/47630502655 + таблица отчёта в `Step Summary`.

## Декларация моделей ИИ

- **Статус:** ИСПОЛЬЗОВАЛ
- **Ссылка на заполненный файл:** [AI_MODELS.md](AI_MODELS.md)

## Остаточные ограничения

- **Что пока не работает или требует дополнительных условий:** Отсутствуют; оба workflow настроены и успешно выполнены на GitHub Actions.
