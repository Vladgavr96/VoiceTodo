# Сервер VoiceTodo

FastAPI API, обработчик Procrastinate (с этапа А2) и миграции Alembic. Python 3.12, зависимости — `uv` (`uv.lock` в репозитории).

## Подготовка

Нужны [uv](https://docs.astral.sh/uv/) и Docker Desktop.

```bash
cd server
uv sync                      # создаёт server/.venv с Python 3.12
cp .env.example .env         # при необходимости поправить значения
```

Все настройки описаны в `.env.example` и `app/settings.py`. Файл `.env` в git не попадает.

## База данных

PostgreSQL запускается из корня репозитория через Docker Compose; порт опубликован только на `127.0.0.1:5432`, данные — в именованном томе `pgdata`.

```bash
docker compose up -d --wait db      # из корня репозитория
```

Пароль по умолчанию — `voicetodo`; другой задаётся переменной `POSTGRES_PASSWORD` (в `.env` в корне репозитория) и тогда же меняется в `DATABASE_URL` и `TEST_DATABASE_URL` в `server/.env`.

Миграции разработки:

```bash
cd server
uv run alembic upgrade head          # применить
uv run alembic revision -m "..."     # новая миграция (только новой ревизией, применённые не редактируются)
```

Тесты используют отдельную базу из `TEST_DATABASE_URL` (имя обязано оканчиваться на `_test`). Она пересоздаётся в начале каждого прогона, миграции применяются один раз, каждый тест выполняется в откатываемой транзакции — см. `docs/adr/0005-test-database.md`.

## Проверка

Полная проверка (должна проходить перед завершением любой задачи; нужна запущенная БД):

```powershell
./scripts/check.ps1     # Windows, из корня репозитория
```

```bash
./scripts/check.sh      # Linux / macOS
```

Скрипт выполняет `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy` (strict), `pytest` и проверку актуальности `docs/openapi.yaml` и `app/prompts/*/schema.json`. Возвращает ненулевой код при любой ошибке.

Тесты с GPU, Ollama или faster-whisper помечены `@pytest.mark.gpu` и по умолчанию исключены:

```bash
uv run pytest -m gpu     # только на целевом ПК
```

## Контракт API и схема ответа модели

`docs/openapi.yaml` и `app/prompts/<версия>/schema.json` генерируются из кода и коммитятся:

```bash
uv run python ../scripts/export_openapi.py           # перезаписать
uv run python ../scripts/export_openapi.py --check   # только проверить
```

## Запуск API

```bash
uv run python -m app.run_api          # http://127.0.0.1:8000, Swagger UI: /docs
```

Точки входа (`app.run_api`, `app.run_worker`, `tests/conftest.py`) вызывают `app/runtime.py`, где на Windows включается `WindowsSelectorEventLoopPolicy`: асинхронный psycopg не работает с `ProactorEventLoop`. Uvicorn запускается с `loop="none"`, чтобы не подменять эту политику; запуск через `uvicorn app.main:app` напрямую на Windows не подходит.

На этапе А0 реализован только `GET /api/health`; остальные маршруты — заглушки с ответом `501` и кодом `not_implemented`.
