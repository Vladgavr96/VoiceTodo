# Контрольный набор сообщений

Синтетические сообщения с ожидаемым результатом выделения объектов (§8, §16). Используется для прогона моделей на целевом ПК (А1), заглушек режима `PIPELINE_MODE=fake` и тестового клиента.

## Правила

- **Без личных записей.** Только придуманные нейтральные фразы. Реальные голосовые сообщения, расшифровки и данные пользователей сюда не добавляются ни в каком виде.
- Аудио записывается нейтральным голосом специально для набора и озвучивает ровно текст кейса.
- Ожидаемый результат следует инструкции модели `server/app/prompts/v1/instruction.md`. Если инструкция меняется (новая версия), ожидания пересматриваются в том же изменении.
- Отчёты прогонов пишутся в `eval/reports/` и в git не попадают: в них есть расшифровки.

## Формат кейса

Файл `cases/NNN-short-slug.json`, `id` совпадает с именем файла без расширения. Структуру проверяет `server/tests/test_eval_cases.py`.

| Поле | Смысл |
|---|---|
| `id` | `NNN-slug` |
| `description` | Что проверяет кейс |
| `tags` | Проверяемые ситуации: `multi_action`, `shopping`, `idea`, `correction`, `relative_date`, `weekday`, `reminder_with_time`, `reminder_without_time`, `mixed_language`, `noise`, `empty`, `day_change`, `ambiguous_category`, `ambiguous_date`, `ambiguous_time`, `due_without_reminder`, `edit_request`, `injection`, `timezone` |
| `text` | Текст фразы (как расшифровка) |
| `recorded_at` | Момент записи, RFC 3339 со смещением, соответствующим `timezone` |
| `sent_at` | Момент отправки, если он важен (смена дня), иначе `null` |
| `timezone` | Часовой пояс IANA на момент записи |
| `categories` | Названия категорий пользователя (из шаблона §8) |
| `expected.drafts` | Ожидаемые черновики; пустой список — ничего не выделять |

Поля ожидаемого черновика: `kind`, `title_hint` (ориентир названия, сравнивается нестрого), `category` (название или `null`), `due_date` (`YYYY-MM-DD`), `due_at` и `reminder_at` (местное время записи `YYYY-MM-DDTHH:MM`), `needs_review`.

## Аудио

Сконвертированные записи лежат в `audio/` под именем кейса: `audio/<id>.webm` (Opus) и `audio/<id>.mp4` (AAC). Исходники кладутся в `audio/src/<id>.<любой формат>` (в git не попадают) и конвертируются:

```powershell
./scripts/make_test_audio.ps1
```

```bash
./scripts/make_test_audio.sh
```

Нужен ffmpeg в `PATH`. Почему без Git LFS — `docs/adr/0006-eval-audio-in-git.md`.
