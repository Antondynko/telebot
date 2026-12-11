# 01_02 — Слой базы данных

**Спринт:** 01 · **Статус:** ✅ · **Зависимости:** 01_01

## Цель

Реализовать слой работы с SQLite: схема `users`/`entries`, инициализация
БД при старте, тонкие CRUD-функции. Бот при запуске создаёт `bot.db`,
если его нет.

## Шаги

### Шаг 1. Схема и инициализация

- [x] В `db.py`: функция `init_db()` — выполняет `CREATE TABLE IF NOT EXISTS`
  для `users` и `entries` по `spec.md` (раздел 5).
- [x] `UNIQUE(user_id, date)` на `entries`, индекс по `user_id`.
- [x] Подключение через `aiosqlite`, путь из `config.db_path`.
- [x] Вызов `init_db()` в `bot.py` при старте (до polling).

**Проверка:** запуск `bot.py` → появляется `bot.db`;
`sqlite3 bot.db .schema` показывает обе таблицы и нужные ограничения.

### Шаг 2. CRUD по `users`

- [x] `get_user(user_id) -> dict | None`
- [x] `create_user(user_id, timezone, survey_time)` — вставка.
- [x] `update_user_settings(user_id, timezone=None, survey_time=None)` —
  частичное обновление.
- [x] `get_all_users() -> list[dict]` — для планировщика (понадобится в 01_04).

**Проверка:** скрипт/`python -c` создаёт пользователя, читает, обновляет,
читает список.

### Шаг 3. CRUD по `entries`

- [x] `save_entry(user_id, date, had_headache, **details)` — **UPSERT** по
  `(user_id, date)` (обновляет существующую запись).
- [x] `get_entry(user_id, date) -> dict | None`
- [x] `get_entries_with_headache(user_id) -> list[dict]` — для отчёта (01_06),
  сортировка по `date DESC`.
- [x] `causes` хранится как JSON-строка (`json.dumps`/`json.loads`).

**Проверка:** сохранить запись → прочитать; сохранить повторно за ту же
дату → запись обновилась, дубликата нет; проверить `had_headache=1` и
фильтрацию.

### Шаг 4. Изоляция и параметризация

- [x] Все запросы — параметризованные (`?`), без f-string в SQL.
- [x] `db.py` не формирует тексты сообщений и не импортирует aiogram.

**Проверка:** код-ревью по `conventions.md`; `grep` по `db.py` не находит
текстов пользователю и импортов aiogram.

## Definition of Done

- `bot.db` создаётся автоматически при старте.
- Схема соответствует `spec.md` (раздел 5).
- CRUD работает и проверен скриптом.
- UPSERT не создаёт дубликатов по `(user_id, date)`.
- `db.py` — тонкий слой без aiogram и без текстов пользователю.
