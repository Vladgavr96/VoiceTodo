# А0-01. Каркас сервера и единая проверка

**Статус:** done
**Epic:** [А0. Подготовка](../epic.md) · **Зависит от планов:** — · **Разделы ТЗ:** §4, §12, §15 · **ADR:** 0004
**Tasks:** [tasks.md](tasks.md)

## TL;DR

> Только для человека. Агент этот раздел не использует (см. docs/stages.md).

Создаём uv-проект `server/` с минимальным FastAPI-приложением: настройки на pydantic-settings, `app/runtime.py` с политикой цикла событий для Windows, точка входа `python -m app` на `127.0.0.1:8000` и `GET /v1/health`. Настраиваем ruff, mypy (strict), pytest с маркерами `gpu` и `audio` и пишем парные `scripts/check.ps1` / `check.sh`; добавляем `.gitignore`, `.gitattributes`, `server/.env.example`. БД, контракт, Problem Details и `PIPELINE_MODE` — в следующих планах. Ключевой риск — проверить, что под Uvicorn в Windows действительно работает `SelectorEventLoop`.

## Цель

После плана в репозитории есть рабочий каркас `server/` и единая проверка (epic, строка 01 декомпозиции): на чистом клоне `uv sync` и `./scripts/check.ps1` (Windows) / `./scripts/check.sh` (Linux) проходят, сервер запускается и отвечает `200` на `GET /v1/health`. Следующие планы добавляют код по правилу «код + тесты + зелёная `scripts/check.*`» (§15 ТЗ, epic «Цель»).

## Объём

**Входит:**
- uv-проект `server/` (`pyproject.toml`, `uv.lock`), Python 3.12 (§4 ТЗ); окружение — `server/.venv` (epic «Сквозные решения»).
- Зависимости из утверждённого списка, нужные этому плану: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`; для разработки — `pytest`, `pytest-asyncio`, `httpx`, `ruff`, `mypy` ([dependencies.md](../../../dependencies.md#утверждённый-стек)). Остальные пакеты подключают планы, которым они нужны.
- `app/settings.py` — единственный класс настроек ([backend.md](../../../backend.md#настройки)): адрес и порт API (`127.0.0.1:8000`, [operations.md](../../../operations.md#компоненты)) и лимиты §11 ТЗ — 120 с, 10 МБ, 6000 символов (epic «Сквозные решения»). `server/.env.example` со всеми настройками.
- `app/runtime.py` — установка `WindowsSelectorEventLoopPolicy` в Windows, вызывается из точки входа и `tests/conftest.py` ([backend.md](../../../backend.md#windows), §12 ТЗ).
- Фабрика приложения FastAPI и точка входа `python -m app` (Uvicorn, один процесс — [operations.md](../../../operations.md#компоненты)).
- `GET /v1/health` — процесс жив, `200` (ADR 0004, [operations.md](../../../operations.md#наблюдаемость)).
- Конфигурация ruff (длина строки 100, правила `E, W, F, I, B, UP, SIM, RUF, ASYNC, DTZ, PTH`), mypy strict с плагином Pydantic, pytest с маркерами `gpu` и `audio`, которые не входят в обычный прогон ([code-quality.md](../../../code-quality.md#python), [testing.md](../../../testing.md#правила-для-серверных-тестов), epic «Сквозные решения»).
- `scripts/check.ps1` и `scripts/check.sh` с одинаковым поведением: `uv sync --locked` → `ruff check` → `ruff format --check` → `mypy` → `pytest` ([code-quality.md](../../../code-quality.md#единая-проверка)).
- `.gitignore` (в том числе `.env`, `data/`, `eval/reports/`, `eval/audio/`, `.tmp/`, `.venv/`, кеши, `.idea/`, `.vscode/`) и `.gitattributes` (`*.ps1` — CRLF, `*.sh` — LF) ([code-quality.md](../../../code-quality.md#что-не-коммитится), [backend.md](../../../backend.md#windows)).
- Раздел «Команды» в `AGENTS.md` — только если фактические команды разойдутся с описанными ([documentation.md](../../../documentation.md#что-обновлять)).

**Не входит:**
- `docker-compose.yml`, SQLAlchemy, Alembic, тестовая база, `Clock`, `DATABASE_URL` / `TEST_DATABASE_URL`; шаг проверки, требующий PostgreSQL → план 02.
- Pydantic-модели контракта, `errors.py`, обработчик Problem Details, маршруты-заглушки, `scripts/export_openapi.py`, `docs/openapi.yaml` и шаг актуальности OpenAPI в проверке → план 04. Ответ `/v1/health` в этом плане — минимальная модель; в контракт и OpenAPI её вносит план 04.
- Настройка `PIPELINE_MODE`, интерфейсы и заглушки конвейера, шаг актуальности JSON-схем промптов → план 05.
- `GET /v1/readiness` → этап, где появляются проверяемые зависимости (БД, каталог данных, Ollama); в epic А0 не входит.
- Структурированные журналы (JSON) по [backend.md](../../../backend.md#журналы) → этап А2, где появляется первая обработка (см. «Допущения»).
- Каталоги `services/`, `domain/`, `db/`, `pipeline/`, `adapters/`, `prompts/`, `migrations/` — создаются планами, в которых появляется их код (epic «Сквозные решения»).
- Pre-commit хук и CI — «желательно» в [code-quality.md](../../../code-quality.md#желательно), в epic не входят.

## Затрагиваемые части

| Часть | Что меняется | Источник |
|---|---|---|
| `server/pyproject.toml`, `server/uv.lock` | Новый uv-проект, зависимости, конфигурация ruff, mypy, pytest | §4 ТЗ; dependencies.md; code-quality.md |
| `server/app/settings.py` | Класс настроек: адрес, порт, лимиты §11 | backend.md «Настройки»; §11 ТЗ |
| `server/app/runtime.py` | Политика цикла событий для Windows | backend.md «Windows»; §12 ТЗ |
| `server/app/main.py`, `server/app/__main__.py` | Фабрика приложения, запуск Uvicorn | operations.md «Компоненты» |
| `server/app/api/health.py` | `GET /v1/health` | ADR 0004; operations.md «Наблюдаемость» |
| `server/tests/conftest.py`, `server/tests/unit/`, `server/tests/integration/` | Вызов `runtime`, тесты настроек, runtime, health | testing.md |
| `server/.env.example` | Все настройки плана | backend.md «Настройки» |
| `scripts/check.ps1`, `scripts/check.sh` | Единая проверка | code-quality.md «Единая проверка» |
| `.gitignore`, `.gitattributes` | Исключения и окончания строк | code-quality.md; privacy.md; backend.md |

## Критерии готовности

- [x] На чистом клоне `cd server; uv sync` создаёт `server/.venv`; `uv sync --locked` не меняет `uv.lock`.
- [x] `./scripts/check.ps1` в Windows и `./scripts/check.sh` в Linux / Git Bash проходят; при внесённой ошибке ruff, mypy или pytest оба скрипта останавливаются с ненулевым кодом.
- [x] `uv run pytest` не запускает тесты с маркерами `gpu` и `audio`; `uv run pytest -m gpu` выбирает только их; неизвестный маркер — ошибка.
- [x] `uv run python -m app` запускает сервер на `127.0.0.1:8000`, `GET /v1/health` отвечает `200` (тест через HTTPX и ручной запуск).
- [x] В Windows внутри запущенного сервера и в тестах цикл событий — `SelectorEventLoop` (тест для pytest; для Uvicorn — проверка из пункта tasks).
- [x] Настройки читаются только в `app/settings.py`; значения лимитов по умолчанию — 120 с, 10 МБ, 6000 символов (тест); каждая настройка есть в `server/.env.example`.
- [x] `git status` после `uv sync` и прогона проверки не показывает `.venv`, кешей ruff/mypy/pytest; `git check-ignore` подтверждает игнорирование `.env`, `data/`, `eval/audio/`, `eval/reports/`, `.tmp/`.
- [x] `git ls-files --eol` показывает CRLF для `*.ps1` и LF для `*.sh`.

## Допущения

- **Версия Python** — `requires-python = ">=3.12,<3.13"`: §4 ТЗ называет 3.12, ограничение сверху не даёт uv выбрать 3.13+.
- **Лимиты §11 добавляются в настройки уже в этом плане**, хотя используются с этапа А2: epic называет их в «Сквозных решениях» о настройках, а `.env.example` сразу документирует ограничения. Имена: `MAX_AUDIO_DURATION_SECONDS`, `MAX_AUDIO_SIZE_BYTES`, `MAX_TEXT_LENGTH`; 10 МБ = 10 × 1024 × 1024 байт.
- **Адрес и порт API** — настройки `API_HOST` (`127.0.0.1`) и `API_PORT` (`8000`) по [operations.md](../../../operations.md#компоненты) и [security.md](../../../security.md) («API слушает `127.0.0.1`»).
- **Расположение health-маршрута** — `app/api/health.py`, подключение роутеров с префиксом `/v1` в фабрике приложения. Структуру `app/api/` для остальных маршрутов задаёт план 04.
- **pytest-asyncio в режиме `auto`** — меньше шаблонного кода в асинхронных тестах; `addopts` содержит `--strict-markers` и `-m "not gpu and not audio"`, явный `-m` в командной строке его переопределяет.
- **Скрипты проверки** вычисляют корень проекта от своего расположения (`$PSScriptRoot` / `dirname "$0"`), выполняют шаги в `server/` через `uv run` и не требуют активации окружения ([agent-workflow.md](../../../agent-workflow.md#1-границы-рабочей-области)).
- **`.gitattributes`** — `* text=auto` плюс явные `*.ps1 eol=crlf` и `*.sh eol=lf`; бинарные форматы аудио (`*.webm`, `*.mp4`, `*.wav`) — `binary`.
- **Журналы** — `logging` без JSON-формата в этом плане: в каркасе нечего журналировать, кроме запуска Uvicorn; формат и поля задаются в А2 вместе с первыми событиями обработки. Если журналы нужны раньше — это правка epic.

## Вопросы к человеку

- [x] **Тело ответа `GET /v1/health`** — ответ: `200` с телом `{"status": "ok"}`, без версии.
- [x] **Незакоммиченные документы** — ответ: документы этапа коммитит человек в `main` до первого пункта; ветка плана `a0-01/server-skeleton` начинается от `main` с ними.

## Риски

- **Uvicorn может переопределить политику цикла событий** и запустить `ProactorEventLoop` в Windows, тогда асинхронный psycopg в плане 02 не заработает (§12 ТЗ, риск epic). Снижаем: точка входа сама создаёт цикл после `runtime`, способ выбирается по исходникам Uvicorn в `server/.venv`, а не по памяти; отдельный пункт tasks проверяет тип цикла в запущенном сервере в Windows.
- **Расхождение `check.ps1` и `check.sh`** — оба скрипта пишутся и меняются в одном пункте; критерий готовности проверяет оба, включая остановку на ошибке.
- **`uv` или Python 3.12 не установлены** в окружении агента — агент даёт команду установки человеку и ставит пункту `[!]`, а не ставит сам ([dependencies.md](../../../dependencies.md#системные-программы-устанавливает-человек)).
- **Окончания строк** — уже закоммиченные `.ps1`/`.sh` при добавлении `.gitattributes` не нормализуются сами; в этом плане скриптов до `.gitattributes` нет, поэтому `.gitattributes` создаётся до скриптов.

## Журнал решений

- 2026-12-21 — план подготовлен по epic А0 (строка 01 декомпозиции).
- 2026-12-21 — `GET /v1/health` отвечает `200` с `{"status": "ok"}` без версии — решение человека; версии не раскрываются (operations.md «Наблюдаемость»).
- 2026-12-21 — документы этапа коммитит в `main` человек, агент работает в ветке `a0-01/server-skeleton` — решение человека.
- 2026-12-21 — тип цикла событий в запущенном Uvicorn проверяется по строке журнала при старте (`logging`, уровень INFO, только имя класса цикла) — другого наблюдаемого способа без нового маршрута нет.
- 2026-12-21 — план утверждён человеком.
- 2026-12-21 — начато выполнение (пункт 1 tasks).
- 2026-12-23 — человек подтвердил проверку на целевом ПК; план закрыт.

## Итоги

**Сделано:** uv-проект `server/` (Python 3.12) с настройками, `app/runtime.py`, фабрикой приложения, `GET /v1/health` и точкой входа `python -m app`; ruff, mypy strict и pytest с маркерами `gpu` и `audio`; `scripts/check.ps1` и `scripts/check.sh`; `.gitignore`, `.gitattributes`, `server/.env.example`. Все критерии готовности выполнены (команды и результаты — в «Заметках» пункта 6 [tasks.md](tasks.md)); проверку на целевом ПК подтвердил человек 2026-12-23.

**Отклонения от плана:** по объёму нет. Решения, принятые при выполнении:
- Uvicorn запускается с `loop="none"`: в режиме `auto` он сам выбирает `ProactorEventLoop` в Windows и игнорирует политику из `app/runtime.py`. Следствие: в Linux не используется uvloop.
- Логгер `app` добавлен в конфигурацию журналов Uvicorn, иначе строка с типом цикла событий не видна.

**Не проверено:** `scripts/check.sh` запускался только в Git Bash, в Linux — нет.

**Перенесено** (по разделу «Не входит»): PostgreSQL, Alembic, `Clock` → план 02; модели контракта, Problem Details, OpenAPI, соглашение об `operation_id` → план 04; `PIPELINE_MODE`, заглушки конвейера, JSON-схемы промптов → план 05; структурированные журналы → этап А2.
