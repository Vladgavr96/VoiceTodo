# А0-01. Каркас сервера и единая проверка — tasks

**План:** [plan.md](plan.md) · **Epic:** [epic.md](../epic.md)

## Сводка

| № | Тип | Статус | Пункт |
|---|---|---|---|
| 1 | impl | [x] | Ветка плана, `.gitignore` и `.gitattributes` |
| 2 | impl | [x] | uv-проект, ruff, mypy, pytest и настройки |
| 3 | impl | [x] | `app/runtime.py` и `tests/conftest.py` |
| 4 | impl | [x] | Приложение, `GET /v1/health` и точка входа `python -m app` |
| 5 | impl | [x] | Единая проверка `scripts/check.ps1` и `scripts/check.sh` |
| 6 | check | [x] | Контрольная точка: критерии готовности плана и цикл событий под Uvicorn |
| 7 | review | [x] | Сводка для человека и [вы] проверка на целевом ПК |

## Пункты

### 1. [x] impl — Ветка плана, `.gitignore` и `.gitattributes`

**Предусловия:** — ; документы этапа (`docs/stages.md`, `docs/stages/A0-setup/`) закоммичены человеком в `main` (plan.md «Вопросы к человеку»)
**Контекст:** plan.md «Объём», «Допущения» (`.gitattributes`), «Риски» (окончания строк); epic.md «Сквозные решения» (тестовые аудио); docs/code-quality.md «Git», «Что не коммитится»; docs/privacy.md (что в `.gitignore`); docs/backend.md «Windows»; docs/agent-workflow.md §1 (`.tmp/`)
**Файлы:** `.gitignore`, `.gitattributes`
**Шаги:**
1. Убедиться, что `git status` в `main` чистый. Если документы этапа не закоммичены — `[!]` и вопрос человеку, ничего не коммитить в `main`.
2. Создать от `main` ветку `a0-01/server-skeleton`.
3. Создать `.gitattributes`: `* text=auto`, `*.ps1 eol=crlf`, `*.sh eol=lf`, `binary` для `*.webm`, `*.mp4`, `*.wav`.
4. Создать `.gitignore` с группами и короткими комментариями: секреты (`.env`, но не `.env.example`); данные (`data/`); eval (`eval/reports/`, `eval/audio/` целиком); временные (`.tmp/`); Python (`.venv/`, `__pycache__/`, `*.pyc`, `.mypy_cache/`, `.ruff_cache/`, `.pytest_cache/`); клиент (`node_modules/`, `dist/`); IDE (`.idea/`, `.vscode/`).
5. Коммит `chore: add gitignore and gitattributes` с `A0-01 #1` в теле. Единая проверка ещё не существует (появится в пункте 5) — отметить это в отчёте.

**Готово, когда:** `git check-ignore -v .env server/.env data/x eval/audio/a.webm eval/audio/src/a.wav eval/reports/r.json .tmp/x server/.venv/x .idea/x` выводит правило для каждого пути, а `git check-ignore server/.env.example` ничего не выводит (код 1).
**Заметки:** `data/` в `.gitignore` не привязан к корню (совпадает с `data/` на любом уровне, в том числе `server/data/`): расположение `DATA_DIR` пока не задано, так надёжнее для приватности. Единой проверки ещё нет (появится в пункте 5) — пункт проверен только командами из «Готово, когда».

### 2. [x] impl — uv-проект, ruff, mypy, pytest и настройки

**Предусловия:** пункт 1
**Контекст:** plan.md «Объём», «Допущения» (версия Python, лимиты, адрес и порт, pytest-asyncio, маркеры); epic.md «Сквозные решения» (корень проекта, зависимости, настройки, тестовые аудио); §4, §11 ТЗ; docs/backend.md «Настройки»; docs/code-quality.md «Python»; docs/dependencies.md «Утверждённый стек»; docs/testing.md «Правила для серверных тестов»
**Файлы:** `server/pyproject.toml`, `server/uv.lock`, `server/app/__init__.py`, `server/app/settings.py`, `server/.env.example`, `server/tests/__init__.py` (если нужен для mypy), `server/tests/unit/test_settings.py`
**Шаги:**
1. Проверить наличие `uv` и Python 3.12 (`uv --version`, `uv python find 3.12`). Если чего-то нет — `[!]` и команда установки для человека; не устанавливать самому.
2. Создать uv-проект в `server/` (не приложение-пакет для публикации), `requires-python = ">=3.12,<3.13"`. Окружение — `server/.venv`. Флаги `uv init` / `uv add` сверять с `uv help`, а не по памяти.
3. Добавить зависимости `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`; для разработки — `pytest`, `pytest-asyncio`, `httpx`, `ruff`, `mypy`. Других пакетов не добавлять.
4. В `pyproject.toml`: ruff (`target-version = "py312"`, `line-length = 100`, `select = ["E","W","F","I","B","UP","SIM","RUF","ASYNC","DTZ","PTH"]`); mypy (`strict = true`, `plugins = ["pydantic.mypy"]`, проверяются `app` и `tests`); pytest (`testpaths = ["tests"]`, `asyncio_mode = "auto"`, маркеры `gpu` и `audio` с описанием, `addopts = "--strict-markers -m 'not gpu and not audio'"`).
5. `app/settings.py`: класс на pydantic-settings, чтение `server/.env` с явной кодировкой `utf-8`; поля с типами, значениями по умолчанию и описаниями: `API_HOST` = `127.0.0.1`, `API_PORT` = `8000`, `MAX_AUDIO_DURATION_SECONDS` = 120, `MAX_AUDIO_SIZE_BYTES` = 10 × 1024 × 1024, `MAX_TEXT_LENGTH` = 6000. Лимиты — положительные числа (ограничение в схеме). Функция получения настроек для внедрения через зависимости.
6. `server/.env.example`: каждая настройка с комментарием и значением по умолчанию.
7. Тесты `tests/unit/test_settings.py`: значения по умолчанию совпадают с §11 ТЗ и operations.md; переменная окружения переопределяет значение (через `monkeypatch`, без чтения реального `.env`); неположительный лимит — ошибка валидации; каждое поле класса есть в `.env.example` (разбор файла относительно расположения теста через `pathlib`).
8. Проверить маркеры: временный тест с `@pytest.mark.gpu` не запускается в `uv run pytest` и выбирается `uv run pytest -m gpu`; тест с неизвестным маркером даёт ошибку. Временный файл удалить до коммита.
9. Коммит `chore(server): bootstrap uv project with settings and tooling` с `A0-01 #2`; в индексе есть `uv.lock`, нет `.venv/` и кешей.

**Готово, когда:** в `server/` последовательно проходят `uv sync --locked`, `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`, `uv run pytest` (каждая — код 0).
**Заметки:** Проект создан `uv init server --bare --app --no-package --vcs none --no-workspace` (только `pyproject.toml`, без `.python-version`: версию ограничивает `requires-python`), окружение — Python 3.12.15. В `[tool.pytest.ini_options]` дополнительно задано `asyncio_default_fixture_loop_scope = "function"` — иначе pytest-asyncio 1.5 выдаёт предупреждение об устаревании. Кроме `tests/__init__.py` добавлен `tests/unit/__init__.py`: пакеты тестов исключают конфликт одноимённых модулей в `unit/` и `integration/` для pytest и mypy. `API_PORT` ограничен диапазоном 1–65535. FastAPI 0.168 тянет транзитивную зависимость `opentelemetry-api` (только API, без SDK и экспортёров). Маркеры проверены временными файлами (удалены): `uv run pytest` — 9 passed, 2 deselected; `-m gpu` — 1 selected; неизвестный маркер — ошибка сбора, код 2.

### 3. [x] impl — `app/runtime.py` и `tests/conftest.py`

**Предусловия:** пункт 2
**Контекст:** plan.md «Объём», «Риски» (политика цикла событий); epic.md «Сквозные решения» (Windows), «Риски»; §12 ТЗ «Особенности Windows»; docs/backend.md «Windows»
**Файлы:** `server/app/runtime.py`, `server/tests/conftest.py`, `server/tests/unit/test_runtime.py`
**Шаги:**
1. `app/runtime.py`: функция настройки окружения процесса, которая в Windows (`sys.platform == "win32"`) устанавливает `asyncio.WindowsSelectorEventLoopPolicy`, а в остальных ОС ничего не меняет. Повторный вызов безопасен. Комментарий со ссылкой на §12 ТЗ (асинхронный psycopg несовместим с `ProactorEventLoop`). Это единственное место в коде, где задаётся политика.
2. `tests/conftest.py` вызывает эту функцию до создания цикла событий тестами. Способ согласования с pytest-asyncio (политика цикла фикстур) сверить с документацией установленной версии в `server/.venv`, а не по памяти.
3. Тесты `tests/unit/test_runtime.py`: в асинхронном тесте под Windows текущий цикл — `asyncio.SelectorEventLoop`; повторный вызов не ломает политику. Проверка зависимости от ОС — через условие внутри теста или `skipif` с причиной в тексте маркера (docs/testing.md «Запрещено»).
4. Коммит `feat(server): set selector event loop policy on windows` с `A0-01 #3`.

**Готово, когда:** в `server/` проходят `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`, `uv run pytest`, и в выводе `uv run pytest -v` тест типа цикла событий выполнен (а не пропущен) в Windows.
**Заметки:** Функция — `app.runtime.configure_runtime()`; при повторном вызове политика не заменяется, если она уже `WindowsSelectorEventLoopPolicy`. Согласование с pytest-asyncio 1.5 (по `pytest_asyncio/plugin.py` в `server/.venv`): стандартная фикстура `event_loop_policy` возвращает глобальную политику, а `Runner` без фабрики цикла создаёт цикл через неё. Поэтому `conftest.py` вызывает `configure_runtime()` в хуке `pytest_configure`; фикстура `event_loop_policy` не переопределяется (в 1.5 это устарело), хук `pytest_asyncio_loop_factories` не нужен. Тесты не зависят от ОС и выполняются везде без `skipif`: `asyncio.SelectorEventLoop` — класс цикла по умолчанию и в Linux. `uv run pytest -v` в Windows: 11 passed, `test_test_event_loop_is_selector_loop` PASSED. Контроль: с `--noconftest` этот тест падает (`ProactorEventLoop`). Раньше в «Заметках» этого пункта по ошибке стояла копия заметок пункта 2; она заменена.

### 4. [x] impl — Приложение, `GET /v1/health` и точка входа `python -m app`

**Предусловия:** пункт 3
**Контекст:** plan.md «Объём», «Допущения» (расположение маршрута), «Вопросы к человеку» (тело ответа), «Журнал решений» (строка журнала с типом цикла), «Риски»; ADR 0004 (префикс `/v1`); docs/operations.md «Компоненты», «Наблюдаемость»; docs/backend.md «Слои», «Журналы», «Windows»; docs/testing.md «Правила для серверных тестов»
**Файлы:** `server/app/main.py`, `server/app/__main__.py`, `server/app/api/__init__.py`, `server/app/api/health.py`, `server/tests/integration/test_health.py`
**Шаги:**
1. `app/api/health.py`: роутер с `GET /health`, модель ответа Pydantic с полем `status` (`"ok"`), ответ `200` `{"status": "ok"}`; `operation_id` и `summary` заданы (docs/api-contract.md «Маршруты»). Никаких версий и сведений об окружении.
2. `app/main.py`: фабрика приложения FastAPI, подключающая роутеры с префиксом `/v1`; настройки получает через функцию из `app/settings.py`, не читает `os.environ`.
3. `app/__main__.py`: вызывает `app/runtime.py`, затем запускает Uvicorn одним процессом (без `reload` и `workers`) на `API_HOST:API_PORT` из настроек. По исходникам Uvicorn в `server/.venv` определить, как он создаёт цикл событий в Windows, и выбрать способ запуска, при котором используется `SelectorEventLoop` (например, создать цикл самим под установленной политикой); выбор и причину записать в «Заметки».
4. При старте приложения писать через `logging` (уровень INFO) одну строку с именем класса текущего цикла событий — и ничего больше (plan.md «Журнал решений»). `print` не использовать.
5. Тест `tests/integration/test_health.py`: через `httpx.AsyncClient` с `ASGITransport` `GET /v1/health` → `200` и тело ровно `{"status": "ok"}`; `GET /health` без префикса → `404`.
6. Ручной запуск: `uv run python -m app`, затем `Invoke-RestMethod http://127.0.0.1:8000/v1/health` → `status = ok`; в журнале старта — строка с `SelectorEventLoop` (в Windows). Остановить только запущенный процесс.
7. Коммит `feat(api): add app factory, health endpoint and entrypoint` с `A0-01 #4`.

**Готово, когда:** в `server/` проходят `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`, `uv run pytest`, а ручной запуск из шага 6 даёт `status = ok` и строку журнала с `SelectorEventLoop`.
**Заметки:** **Запуск Uvicorn.** В Uvicorn 0.58 (`server/.venv`) `Server.run()` вызывает `asyncio.run(..., loop_factory=config.get_loop_factory())`; при `loop="auto"` (без uvloop в Windows) фабрика — `uvicorn.loops.asyncio:asyncio_loop_factory`, которая в Windows без подпроцесса явно возвращает `ProactorEventLoop` и политику игнорирует (контроль: `Config(loop="auto").get_loop_factory()` → `ProactorEventLoop`). Выбран `loop="none"`: фабрика `None`, и `asyncio.Runner` создаёт цикл через `events.new_event_loop()`, то есть через политику из `configure_runtime()`. Политика по-прежнему задаётся только в `app/runtime.py`; альтернатива `loop="asyncio:SelectorEventLoop"` выбирала бы класс цикла в обход политики, вторым местом. Побочный эффект: в Linux uvloop тоже не используется (стандартный цикл asyncio). **Журнал.** Строка о цикле пишется в `lifespan` приложения логгером `app.main`; стандартная конфигурация журналов Uvicorn настраивает только свои логгеры, поэтому `__main__.py` передаёт её копию с логгером `app` (INFO, тот же обработчик stderr). В Windows имя класса — `_WindowsSelectorEventLoop` (так `asyncio.SelectorEventLoop` называется в Windows). **Настройки.** Фабрике `create_app()` настройки пока не нужны, она их не получает; `API_HOST`/`API_PORT` берёт `__main__.py` через `get_settings()`. `operation_id` — `get_health` (snake_case: соглашения об именах в docs/api-contract.md нет, уточнит план 04). Добавлен `tests/integration/__init__.py` (как `tests/unit/__init__.py` в пункте 2). Проверено: ruff, format, mypy — код 0; `uv run pytest -v` — 13 passed. Ручной запуск в Windows: `Invoke-RestMethod` → `status : ok`; журнал старта — `INFO:     Event loop: _WindowsSelectorEventLoop`, в журнале доступа `"GET /v1/health HTTP/1.1" 200 OK`; процесс остановлен.

### 5. [x] impl — Единая проверка `scripts/check.ps1` и `scripts/check.sh`

**Предусловия:** пункт 4
**Контекст:** plan.md «Объём», «Допущения» (скрипты проверки), «Риски» (расхождение скриптов); docs/code-quality.md «Единая проверка»; docs/agent-workflow.md §1, §11; AGENTS.md «Команды»
**Файлы:** `scripts/check.ps1`, `scripts/check.sh`, при необходимости `AGENTS.md`, `docs/code-quality.md`
**Шаги:**
1. `scripts/check.ps1`: описание в начале, `Set-StrictMode -Version Latest`, `$ErrorActionPreference = "Stop"`; путь к `server/` от `$PSScriptRoot`; шаги `uv sync --locked` → `uv run ruff check` → `uv run ruff format --check` → `uv run mypy` → `uv run pytest`; после каждой внешней команды проверка `$LASTEXITCODE` и выход с ненулевым кодом; перед шагом — понятная строка с его названием. Файлы не меняются.
2. `scripts/check.sh`: те же шаги в том же порядке, `set -euo pipefail`, путь от расположения скрипта; файл с LF и признаком исполняемого файла в git (`git update-index --chmod=+x`).
3. Шаги, которые добавят планы 02, 04, 05 (PostgreSQL, актуальность `docs/openapi.yaml` и JSON-схем), сейчас **не добавлять** и не имитировать.
4. Проверить оба скрипта: успешный прогон; затем временная ошибка ruff в новом файле внутри `server/tests/` — оба скрипта останавливаются на шаге ruff с ненулевым кодом; временный файл удалить.
5. Сверить раздел «Команды» `AGENTS.md` и `docs/code-quality.md` с фактическими командами; править только при расхождении.
6. Коммит `chore: add unified check scripts` с `A0-01 #5`.

**Готово, когда:** из корня проекта `./scripts/check.ps1` (PowerShell) и `./scripts/check.sh` (Git Bash или Linux) завершаются с кодом 0.
**Заметки:** Оба скрипта перед каждым шагом печатают `==> [server] <шаг>`, при ошибке — `FAILED: [server] <шаг> (exit code N)` и выходят с кодом упавшей команды; в конце — `All checks passed.`. `check.ps1` выполняет шаги внутри `Push-Location`/`Pop-Location` (`finally`), поэтому текущий каталог вызывающей сессии не меняется. В `check.sh` путь — от `BASH_SOURCE[0]`, код возврата шага сохраняется явно, чтобы вывести строку `FAILED` до выхода (при `set -e` иначе скрипт завершился бы молча). Проверено в Windows (PowerShell 7 и Git Bash): оба — 13 passed, код 0. Временный `server/tests/test_tmp_ruff_error.py` с неиспользуемым импортом: оба скрипта остановились на `ruff check` с кодом 1 (F401), файл удалён. `git ls-files --eol scripts/`: `check.ps1` — `i/lf w/crlf attr/text eol=crlf`, `check.sh` — `i/lf w/lf attr/text eol=lf`, режим `100755`; рабочая копия `check.ps1` после создания была в LF и вручную приведена к CRLF (как при checkout). Раздел «Команды» `AGENTS.md` совпадает с фактическими командами — не менялся. `docs/code-quality.md` описывает целевой состав проверки (PostgreSQL, актуальность OpenAPI и JSON-схем) — эти шаги добавят планы 02, 04, 05 (шаг 3), поэтому документ не менялся.

### 6. [x] check — Контрольная точка: критерии готовности плана и цикл событий под Uvicorn

**Предусловия:** пункты 1–5
**Контекст:** plan.md «Критерии готовности», «Риски»; docs/stages.md «Цикл этапа» (п. 7)
**Файлы:** `docs/stages/A0-setup/01-server-skeleton/plan.md` (отметки критериев), при найденных проблемах — исправления в файлах плана
**Шаги:**
1. Чистый клон ветки в `.tmp/` (`git clone` локального репозитория): `cd server; uv sync`, затем `./scripts/check.ps1` и `./scripts/check.sh` из клона. Каталог `.tmp/` после проверки удалить (его создал агент).
2. Пройти каждый критерий готовности plan.md и записать команду и результат: `uv sync --locked` не меняет `uv.lock`; поведение маркеров; `/v1/health`; цикл событий под Uvicorn в Windows (строка журнала старта); `git status` после проверки чистый; `git check-ignore` для путей из пункта 1; `git ls-files --eol scripts/` — CRLF для `.ps1`, LF для `.sh`.
3. Проверить, что `os.environ` не читается вне `app/settings.py` (поиск по `server/app/`), и что в коде нет `print`.
4. Отметить выполненные критерии в plan.md. Невыполненный критерий — не исправлять «заодно»: описать в «Заметках» и предложить пункт `6a`.
5. Коммит `docs: mark A0-01 readiness criteria` с `A0-01 #6`, если менялись документы.

**Готово, когда:** все критерии готовности в plan.md отмечены `[x]` с командами проверки в «Заметках», кроме проверки на целевом ПК человеком (пункт 7).
**Заметки:** Все критерии выполнены, пункт `6a` не нужен. Проверено 2026-12-23 в Windows (PowerShell 7 и Git Bash) на чистом клоне коммита `cf4ba60` в `.tmp/clone`; в Linux не запускалось. По критериям plan.md:
1. **Клон и `uv.lock`:** `git clone . .tmp/clone`, `uv sync` — код 0, создан `server/.venv` (Python 3.12.15); `uv sync --locked` — код 0, `sha256sum uv.lock` до и после совпадает.
2. **Скрипты:** `./scripts/check.ps1` и `./scripts/check.sh` — 13 passed, код 0. С временным файлом `server/tests/test_tmp_probe.py` с ошибкой по очереди для `ruff check`, `ruff format --check`, `mypy`, `pytest` оба скрипта останавливались на нужном шаге с кодом 1.
3. **Маркеры** (временные тесты): `uv run pytest` — 13 passed, 2 deselected; `-m gpu` — 1 passed, 14 deselected; `-m audio` — 1 passed, 14 deselected; неизвестный маркер — ошибка сбора, код 2.
4. **Health:** `uv run python -m app` слушает `127.0.0.1:8000`, `Invoke-WebRequest http://127.0.0.1:8000/v1/health` — `200`, `{"status":"ok"}`; тесты `test_health.py` проходят.
5. **Цикл событий:** в журнале старта Uvicorn — `INFO:     Event loop: _WindowsSelectorEventLoop`; `test_test_event_loop_is_selector_loop` — PASSED. Процесс остановлен, порт свободен.
6. **Настройки:** поиск `os.environ`, `getenv`, `import os` и `print(` по `server/app/` ничего не нашёл; `test_defaults_match_technical_design` и `test_every_setting_is_documented_in_env_example` — PASSED.
7. **Git:** `git status --short` после `uv sync` и обеих проверок пуст; `git check-ignore -v` выводит правило для всех путей из пункта 1, для `server/.env.example` — код 1.
8. **Окончания строк:** `git ls-files --eol scripts/` — `check.ps1` `w/crlf`, `check.sh` `w/lf`.

Каталог `.tmp/` удалён.

### 7. [x] review — Сводка для человека и [вы] проверка на целевом ПК

**Предусловия:** пункт 6
**Контекст:** plan.md целиком; epic.md «Риски» (проверка на целевом ПК в планах 01–02); docs/stages.md «Цикл этапа» (п. 7); docs/agent-workflow.md §9
**Файлы:** `docs/stages/A0-setup/01-server-skeleton/plan.md` («Итоги», статус), `docs/stages/A0-setup/epic.md` (строка 01 декомпозиции)
**Шаги:**
1. Подготовить сводку: список коммитов ветки, что сделано по каждому пункту, отклонения от плана, решения, принятые самостоятельно (способ запуска Uvicorn и др.), что перенесено в планы 02, 04, 05.
2. Дать человеку команды PowerShell для проверки на целевом ПК: `git switch a0-01/server-skeleton`, `cd server; uv sync`, `cd ..; ./scripts/check.ps1`, `cd server; uv run python -m app` и `Invoke-RestMethod http://127.0.0.1:8000/v1/health`, что искать в журнале старта (`SelectorEventLoop`).
3. **[вы]** Человек выполняет команды и сообщает результат. Агент результат не имитирует.
4. После подтверждения: заполнить «Итоги» plan.md, поставить плану `done`, обновить строку 01 в декомпозиции epic; коммит `docs: close A0-01` с `A0-01 #7`. Слияние в `main` и `push` — только по указанию человека.

**Готово, когда:** человек подтвердил, что `./scripts/check.ps1` прошёл и `/v1/health` ответил на целевом ПК; plan.md — `done` с заполненными «Итогами», строка 01 в epic — `done`.
**Заметки:** 2026-12-23 человек подтвердил проверку на целевом ПК (общим ответом «всё готово», без вывода команд). Агент перед передачей команд запустил `./scripts/check.ps1` в своём окружении: 13 passed, код 0. Слияние в `main` и `push` не выполнялись.
