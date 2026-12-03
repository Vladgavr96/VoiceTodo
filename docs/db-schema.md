# Схема базы данных

Черновик этапа А0 по §6, §8, §9, §11, §13 документа. Таблицы создаются миграциями Alembic на этапах А2 и А5; при расхождении с миграциями источником истины становится миграция, а этот документ обновляется в том же изменении.

## Общие правила

- Первичные ключи — `uuid` (UUIDv7, создаёт сервер). Исключение — `sources.client_id`: его создаёт клиент, это ключ идемпотентности.
- Моменты времени — `timestamptz`; календарные даты — `date`; часовой пояс — `text` с названием IANA (проверяется приложением через `zoneinfo`).
- Каждая пользовательская таблица содержит `user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE`. Удаление пользователя удаляет все его данные (§13); аудиофайлы удаляет административная команда.
- **Составные внешние ключи по владельцу.** Ссылки между пользовательскими таблицами идут парой `(user_id, <id>)` на уникальный ключ `(user_id, id)` целевой таблицы. Так база сама не даёт сослаться на категорию, запись или объект другого пользователя — в дополнение к фильтрации в репозиториях.
- Для `ON DELETE SET NULL` у составных ключей используется форма PostgreSQL 15+ со списком столбцов: `ON DELETE SET NULL (category_id)`, чтобы не обнулять `user_id`.
- Перечисления хранятся как `text` с `CHECK (... IN (...))`, а не как типы `ENUM` PostgreSQL: новое значение добавляется миграцией без `ALTER TYPE`.
- `created_at` и `updated_at` — `timestamptz NOT NULL DEFAULT now()`; `updated_at` обновляет приложение.
- Имена ограничений — по соглашению `app/db/base.py` (`pk_`, `fk_`, `uq_`, `ck_`, `ix_`).

## Когда создаётся таблица

| Таблица | Этап | Пользовательская (`user_id`) |
|---|---|---|
| `users` | А2 | — (сам владелец) |
| `sessions` | А2 | да |
| `categories` | А2 | да |
| `sources` | А2 | да |
| `processing_attempts` | А2 | да |
| `drafts` | А2 | да |
| `items` | А2 | да |
| `invites` | А5 | нет, см. ниже |
| `push_subscriptions` | А5 | да |
| `reminders` | А5 | да |
| схема `procrastinate` | А2 | нет, служебная очередь |

Сессии создаются в А2 административной командой для тестового клиента; вход по паролю и приглашения — в А5.

## Таблицы

### `users`

| Столбец | Тип | Ограничения |
|---|---|---|
| `id` | `uuid` | PK |
| `name` | `text` | NOT NULL, длина 1–64 |
| `password_hash` | `text` | NOT NULL; argon2id. Пользователь создаётся при принятии приглашения (или административной командой) |
| `timezone` | `text` | NOT NULL, IANA |
| `default_reminder_time` | `time` | NOT NULL DEFAULT `'09:00'` |
| `is_blocked` | `boolean` | NOT NULL DEFAULT `false` |
| `created_at`, `updated_at` | `timestamptz` | NOT NULL |

- Уникальный индекс `uq_users_name_lower` на `lower(name)`: имя для входа без учёта регистра.

### `invites` (А5)

Не принадлежит пользователю до использования, поэтому `user_id` нет; доступ только из административных команд и маршрута принятия приглашения.

| Столбец | Тип | Ограничения |
|---|---|---|
| `id` | `uuid` | PK |
| `code_hash` | `bytea` | NOT NULL, UNIQUE; SHA-256 кода, сам код не хранится |
| `created_by` | `text` | NOT NULL; кто создал (имя администратора/ОС-пользователя) |
| `created_at` | `timestamptz` | NOT NULL |
| `expires_at` | `timestamptz` | NOT NULL |
| `used_by_user_id` | `uuid` | NULL, FK `users(id)` ON DELETE SET NULL |
| `used_at` | `timestamptz` | NULL |

- `CHECK (used_by_user_id IS NULL OR used_at IS NOT NULL)`. Обратное не требуется: после удаления пользователя `used_at` остаётся как факт использования приглашения.

### `sessions`

| Столбец | Тип | Ограничения |
|---|---|---|
| `id` | `uuid` | PK |
| `user_id` | `uuid` | NOT NULL, FK |
| `token_hash` | `bytea` | NOT NULL, UNIQUE; SHA-256 токена, токен не хранится |
| `device` | `text` | NULL; описание устройства (User-Agent, укороченный) |
| `created_at` | `timestamptz` | NOT NULL |
| `last_used_at` | `timestamptz` | NOT NULL |
| `revoked_at` | `timestamptz` | NULL — сессия активна |

- UNIQUE `(user_id, id)` — цель составного ключа из `push_subscriptions`.
- Индекс `(user_id)`.

### `push_subscriptions` (А5)

| Столбец | Тип | Ограничения |
|---|---|---|
| `id` | `uuid` | PK |
| `user_id` | `uuid` | NOT NULL, FK |
| `session_id` | `uuid` | NOT NULL; FK `(user_id, session_id)` → `sessions(user_id, id)` ON DELETE CASCADE |
| `endpoint` | `text` | NOT NULL |
| `p256dh` | `text` | NOT NULL |
| `auth` | `text` | NOT NULL |
| `state` | `text` | NOT NULL, `active` \| `expired` |
| `created_at`, `updated_at` | `timestamptz` | NOT NULL |

- UNIQUE `(user_id, endpoint)`: повторная регистрация того же устройства обновляет строку.
- При выходе подписка сессии удаляется; при ответе push-сервиса 404/410 — удаляется (§10). Состояние `expired` — для временных отказов, решение в А5.
- Ключи подписки не пишутся в журналы.

### `categories`

| Столбец | Тип | Ограничения |
|---|---|---|
| `id` | `uuid` | PK |
| `user_id` | `uuid` | NOT NULL, FK |
| `name` | `text` | NOT NULL, длина 1–64 |
| `description` | `text` | NOT NULL DEFAULT `''`, до 300 символов; передаётся модели |
| `position` | `integer` | NOT NULL |
| `created_at`, `updated_at` | `timestamptz` | NOT NULL |

- UNIQUE `(user_id, id)` — цель составных ключей.
- Уникальный индекс `(user_id, lower(name))`.
- Индекс `(user_id, position)`.
- Шесть начальных категорий (§8) копируются из шаблона в коде при создании пользователя; отдельной таблицы шаблона нет. «Без категории» — `NULL` в ссылающихся таблицах.

### `sources` — входящие записи

| Столбец | Тип | Ограничения |
|---|---|---|
| `id` | `uuid` | PK |
| `user_id` | `uuid` | NOT NULL, FK |
| `client_id` | `uuid` | NOT NULL; UUIDv7 клиента |
| `input_type` | `text` | NOT NULL, `voice` \| `text` |
| `recorded_at` | `timestamptz` | NOT NULL |
| `timezone` | `text` | NOT NULL, IANA на момент записи |
| `status` | `text` | NOT NULL, см. «Состояния» |
| `status_changed_at` | `timestamptz` | NOT NULL; для поиска зависших записей |
| `content_sha256` | `bytea` | NOT NULL; контрольная сумма аудиофайла или текста (UTF-8) |
| `audio_path` | `text` | NULL; путь относительно `DATA_DIR`: `audio/<user_id>/<id>.<ext>` |
| `audio_mime_type` | `text` | NULL, `audio/webm` \| `audio/mp4` (по реальному содержимому) |
| `audio_size_bytes` | `integer` | NULL |
| `audio_duration_seconds` | `numeric(6,2)` | NULL |
| `input_text` | `text` | NULL; исходный текст для `input_type = text` |
| `transcript` | `text` | NULL; результат распознавания |
| `transcript_language` | `text` | NULL |
| `error_code` | `text` | NULL; код последней ошибки (`failed`) |
| `confirmed_at` | `timestamptz` | NULL; момент подтверждения черновиков |
| `created_at`, `updated_at` | `timestamptz` | NOT NULL |

Ограничения:

- UNIQUE `(user_id, client_id)` — идемпотентность приёма (§6). Тот же `client_id` у другого пользователя — другая запись.
- UNIQUE `(user_id, id)` — цель составных ключей.
- `CHECK`: `input_type = 'voice'` ⇒ `audio_path`, `audio_mime_type`, `audio_size_bytes` NOT NULL и `input_text` NULL; `input_type = 'text'` ⇒ `input_text` NOT NULL и `audio_path` NULL.
- `CHECK (status = 'failed' OR error_code IS NULL)` не ставится: код последней ошибки сохраняется после успешного повтора для диагностики; его смысл — «последняя ошибка», а не «текущая».

Индексы:

- `(user_id, created_at DESC, id DESC)` — история с пагинацией по курсору.
- Частичный `(status_changed_at) WHERE status = 'queued'` — повторная постановка зависших записей раз в минуту (А3).

Расшифровка и текст не попадают в журналы (§13).

### `processing_attempts`

| Столбец | Тип | Ограничения |
|---|---|---|
| `id` | `uuid` | PK |
| `user_id` | `uuid` | NOT NULL, FK |
| `source_id` | `uuid` | NOT NULL; FK `(user_id, source_id)` → `sources(user_id, id)` ON DELETE CASCADE |
| `stage` | `text` | NOT NULL, `transcribing` \| `extracting` |
| `attempt_no` | `integer` | NOT NULL, ≥ 1 |
| `model` | `text` | NOT NULL; например `whisper-small/cpu-int8`, `qwen3.5:4b@<digest>` |
| `prompt_version` | `text` | NULL; обязателен для `extracting` |
| `outcome` | `text` | NOT NULL, `running` \| `succeeded` \| `failed` |
| `error_code` | `text` | NULL; диагностический код (§14), без текста сообщения |
| `started_at` | `timestamptz` | NOT NULL |
| `finished_at` | `timestamptz` | NULL |

- UNIQUE `(source_id, stage, attempt_no)`.
- `CHECK (stage <> 'extracting' OR prompt_version IS NOT NULL)`.
- `CHECK ((outcome = 'running') = (finished_at IS NULL))`.
- Длительность этапа — `finished_at - started_at`; ожидание в очереди — от `sources.created_at` до первой попытки.

### `drafts` — черновики

| Столбец | Тип | Ограничения |
|---|---|---|
| `id` | `uuid` | PK |
| `user_id` | `uuid` | NOT NULL, FK |
| `source_id` | `uuid` | NOT NULL; FK `(user_id, source_id)` → `sources` ON DELETE CASCADE |
| `position` | `integer` | NOT NULL; порядок в ответе модели |
| `origin` | `text` | NOT NULL, `model` \| `user` (добавлен пользователем при подтверждении) |
| `prompt_version` | `text` | NULL; для `origin = model` |
| `kind` | `text` | NOT NULL, `task` \| `shopping` \| `note` |
| `title` | `text` | NOT NULL |
| `description` | `text` | NULL |
| `category_id` | `uuid` | NULL; FK `(user_id, category_id)` → `categories` ON DELETE SET NULL (`category_id`) |
| `due_date` | `date` | NULL |
| `due_at` | `timestamptz` | NULL |
| `reminder_at` | `timestamptz` | NULL |
| `source_fragment` | `text` | NOT NULL DEFAULT `''` |
| `needs_review` | `boolean` | NOT NULL |
| `review_reason` | `text` | NULL |
| `state` | `text` | NOT NULL, `proposed` \| `confirmed` \| `discarded` |
| `item_id` | `uuid` | NULL; FK `(user_id, item_id)` → `items` ON DELETE SET NULL (`item_id`) |
| `created_at`, `updated_at` | `timestamptz` | NOT NULL |

- Поля `kind`…`review_reason` — предложение модели после проверки сервером и нормализации дат в `timestamptz`; они не меняются. Правки пользователя попадают в созданный объект (`items`); связь — `item_id`. Так сохраняется, что предложила модель и что подтвердил пользователь.
- UNIQUE `(source_id, position)`.
- `CHECK (NOT (due_date IS NOT NULL AND due_at IS NOT NULL))`.
- `CHECK ((state = 'confirmed') = (item_id IS NOT NULL))` не ставится из-за `ON DELETE SET NULL`: удалённый позже объект оставляет черновик подтверждённым.

### `items` — объекты органайзера

| Столбец | Тип | Ограничения |
|---|---|---|
| `id` | `uuid` | PK |
| `user_id` | `uuid` | NOT NULL, FK |
| `kind` | `text` | NOT NULL, `task` \| `shopping` \| `note` |
| `category_id` | `uuid` | NULL; FK `(user_id, category_id)` → `categories` ON DELETE SET NULL (`category_id`) |
| `title` | `text` | NOT NULL, 1–200 |
| `description` | `text` | NULL |
| `status` | `text` | NULL; для задач `planned` \| `in_progress` \| `done` \| `archived` |
| `purchased` | `boolean` | NULL; для покупок |
| `due_date` | `date` | NULL |
| `due_at` | `timestamptz` | NULL |
| `source_id` | `uuid` | NULL; FK `(user_id, source_id)` → `sources` ON DELETE SET NULL (`source_id`); NULL для ручного создания |
| `created_at`, `updated_at` | `timestamptz` | NOT NULL |

- UNIQUE `(user_id, id)`.
- `CHECK ((kind = 'task') = (status IS NOT NULL))`, `CHECK ((kind = 'shopping') = (purchased IS NOT NULL))`.
- `CHECK (NOT (due_date IS NOT NULL AND due_at IS NOT NULL))` — срок либо датой, либо моментом; дата без времени не превращается в полночь.
- Индексы: `(user_id, kind, category_id)`, `(user_id, due_date)`, `(user_id, due_at)`.
- Идемпотентность подтверждения: объекты создаются в одной транзакции с `sources.confirmed_at` и `drafts.state = confirmed`; повторный вызов при заполненном `confirmed_at` возвращает уже связанные объекты.

### `reminders` (А5)

| Столбец | Тип | Ограничения |
|---|---|---|
| `id` | `uuid` | PK |
| `user_id` | `uuid` | NOT NULL, FK |
| `item_id` | `uuid` | NOT NULL; FK `(user_id, item_id)` → `items` ON DELETE CASCADE |
| `remind_at` | `timestamptz` | NOT NULL |
| `state` | `text` | NOT NULL, `pending` \| `sent` \| `missed` \| `cancelled` |
| `sent_at` | `timestamptz` | NULL |
| `sent_late` | `boolean` | NOT NULL DEFAULT `false`; отправлено с опозданием (§10) |
| `created_at`, `updated_at` | `timestamptz` | NOT NULL |

- UNIQUE `(item_id)`: у объекта одно однократное напоминание (§3); изменение времени обновляет строку.
- Частичный индекс `(remind_at) WHERE state = 'pending'` — выборка периодической задачей.
- `CHECK ((state = 'sent') = (sent_at IS NOT NULL))`.

Открытый вопрос для А5: таблица напоминаний появляется позже `items`. Напоминания объектов, подтверждённых на этапах А2–А4, остаются в `drafts.reminder_at`; нужно ли миграции А5 создавать по ним строки `reminders`, решается в А5 (только добавление строк, существующие данные не меняются).

### Очередь Procrastinate (А2)

Таблицы Procrastinate создаются миграцией Alembic из SQL-схемы установленной версии Procrastinate; при обновлении библиотеки её миграции применяются новой ревизией Alembic. Задание ссылается на запись только идентификатором (`source_id`) и `queueing_lock = source_id`; пользовательских данных в аргументах заданий нет.

## Состояния и переходы

### Входящая запись (`sources.status`)

```text
queued --> transcribing --> extracting --> ready_for_review
  |              |               |
  |              +-----> failed <+
  +--(текст или готовая расшифровка)--> extracting

failed --(retry)--> queued
любое, кроме ready_for_review --> cancelled
```

| Переход | Когда |
|---|---|
| → `queued` | Приём файла или текста (одна транзакция с записью строки) |
| `queued` → `transcribing` | Задание начало распознавание (голос) |
| `queued` → `extracting` | Текстовая запись или расшифровка уже сохранена |
| `transcribing` → `extracting` | Расшифровка сохранена |
| `extracting` → `ready_for_review` | Черновики созданы (в том числе пустой список) |
| `transcribing` / `extracting` → `failed` | Ошибка этапа после исчерпания повторов; `error_code` заполнен |
| `failed` → `queued` | `POST /api/sources/{id}/retry`; задание выполнит только недостающие этапы |
| → `cancelled` | Отмена пользователем или администратором (маршрут — после А0) |

- Запись в `queued` обязана быть обработана: зависшие записи ставятся в очередь повторно (А3).
- Подтверждение (`confirmed_at`) не является состоянием обработки и возможно в `ready_for_review` и `failed` (§9).
- Повторная обработка не пересоздаёт черновики, если они уже есть, и не трогает подтверждённые объекты.

### Черновик (`drafts.state`)

`proposed` → `confirmed` (создан объект) или `proposed` → `discarded` (пользователь удалил черновик при подтверждении). Конечные состояния не меняются.

### Задача (`items.status`)

Статусы `planned`, `in_progress`, `done`, `archived`; переходы между ними свободные (пользователь может вернуть выполненную задачу). Новая задача — `planned`. Покупка — `purchased` true/false. У заметки статуса нет.

### Напоминание (`reminders.state`)

| Переход | Когда |
|---|---|
| → `pending` | Создание или изменение времени напоминания |
| `pending` → `sent` | Отправлено (опоздание до 12 часов — `sent_late = true`) |
| `pending` → `missed` | Опоздание больше 12 часов (ПК был выключен) |
| `pending` → `cancelled` | Напоминание удалено, объект выполнен или удалён |

Отправка идемпотентна: строка переводится в `sent` в той же транзакции, что выбирает её (`SELECT ... FOR UPDATE SKIP LOCKED`), повторно не отправляется.
