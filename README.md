# PyRepo Audit — статический анализатор качества Python-репозиториев

**PyRepo Audit** (`pyrepo_audit`) — CLI-инструмент на стандартной библиотеке Python 3.11+ для статического AST-анализа кода и проверки гигиены конфигурации репозитория без выполнения анализируемого кода.

## Какую задачу решает

При развитии Python-проектов важно контролировать не только синтаксис, но и поддерживаемость кода (цикломатическую сложность, длину функций, опасные паттерны вроде `except:` и изменяемых аргументов по умолчанию) и чистоту конфигурации (`pyproject.toml`, незакреплённые или дублирующиеся зависимости в `requirements*.txt`, `.gitignore`).

**Результат работы:** инструмент формирует 4 файла отчёта в указанной директории:
- `audit_report.html` — автономная HTML-панель со сводкой, оценкой здоровья (0–100, грейд A–F), таблицей замечаний и метриками по файлам;
- `audit_report.md` — Markdown-отчёт (в CI также публикуется в GitHub Actions Step Summary);
- `audit_report.json` — структурированный машиночитаемый отчёт;
- `manifest.json` — манифест артефакта.

## Архитектура проекта

- `src/pyrepo_audit/ast_analyzer.py` — парсинг `.py`-файлов через `ast`, расчёт цикломатической сложности, покрытия docstring и поиск антипаттернов (`AST000`–`AST005`).
- `src/pyrepo_audit/config_analyzer.py` — проверка `pyproject.toml` (`tomllib`), `requirements*.txt` (`DEP001`–`DEP002`) и `.gitignore` (`CFG001`–`CFG005`).
- `src/pyrepo_audit/scorer.py` — агрегация метрик и расчёт итогового балла (0–100) и грейда (`A`–`F`).
- `src/pyrepo_audit/reporter.py` — генерация `JSON`, `Markdown`, `HTML` и `manifest.json`.
- `src/pyrepo_audit/cli.py` — CLI-интерфейс (`python -m pyrepo_audit`).
- `data/sample_projects/` — эталонные мини-проекты (`clean_service` и `legacy_app`) для демонстрации работы анализатора в Project CI.

## Локальный запуск

```bash
# Анализ текущего репозитория
PYTHONPATH=src python -m pyrepo_audit --target . --output dist/repo-audit --fail-on error

# Анализ демонстрационного проекта с антипаттернами
PYTHONPATH=src python -m pyrepo_audit --target data/sample_projects/legacy_app --output dist/sample-legacy --fail-on none
```

Запуск всех проверок качества локально:

```bash
python -m pip install -r requirements-dev.txt
python scripts/quality_gate.py
```

## Два процесса GitHub Actions

1. **Quality CI** (`.github/workflows/01-quality.yml`) — запускается автоматически на `push` (`main`, `master`), `pull_request` и вручную (`workflow_dispatch`). Выполняет 7 проверок через `scripts/quality_gate.py`:
   - `ruff check` и `ruff format --check` (линтер и форматирование);
   - `mypy src` (статическая проверка типов);
   - `pytest -v` (юнит- и поведенческие тесты `pyrepo_audit`);
   - `python -m pyrepo_audit --target .` (самоаудит собственного кода);
   - `scripts/repo_hygiene.py` и `scripts/check_ai_declaration.py`.
2. **Project CI** (`.github/workflows/02-project.yml`) — запускается вручную (`workflow_dispatch` с параметрами `target_path` и `max_complexity`) и при изменениях в `src/**` или `data/**`. Выполняет аудит самого репозитория и эталонных проектов `clean_service` / `legacy_app`, публикует Markdown-отчёт в `Step Summary`, загружает артефакт `project-audit-report` (`audit_report.html`, `audit_report.md`, `audit_report.json`) и проверяет его схему во втором job (`verify-artifact`).

## Документация и сдача

- [SUBMISSION.md](SUBMISSION.md) — навигация для преподавателя и ссылки на запуски/артефакты.
- [AI_MODELS.md](AI_MODELS.md) — декларация использованных моделей ИИ.
