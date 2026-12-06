# 01_01 — Каркас проекта

**Спринт:** 01 · **Статус:** ⏳ · **Зависимости:** нет

## Цель

Поднять каркас проекта: структура файлов, загрузка конфига из `.env`,
логирование в stdout, запуск бота с `/start`-заглушкой.
После задачи бот запускается и отвечает на `/start`.

## Шаги

### Шаг 1. Структура репозитория и служебные файлы

- Создать пустые файлы по структуре из `spec.md` (раздел 2): `bot.py`,
  `config.py`, `db.py`, `keyboards.py`, `handlers.py`, `scheduler.py`,
  `reports.py`.
- `requirements.txt`: `aiogram`, `APScheduler`, `aiosqlite`, `python-dotenv`.
- `.env.example` с переменными из `spec.md` (раздел 7).
- `.gitignore`: `.env`, `bot.db`, `__pycache__/`, `*.pyc`.

**Проверка:** `pip install -r requirements.txt` проходит без ошибок;
структура совпадает со `spec.md`.

### Шаг 2. `config.py` — загрузка настроек

- `@dataclass(frozen=True) Config` с полями: `bot_token`, `log_level`,
  `db_path`, `default_survey_time`, `default_timezone`.
- Загрузка через `python-dotenv` + `os.getenv` с дефолтами.
- Валидация: если `BOT_TOKEN` отсутствует — `RuntimeError` с понятным
  сообщением.
- Создать `.env` локально (не в git) на основе `.env.example`.

**Проверка:** `python -c "from config import load_config; print(load_config())"`
печатает конфиг; без `BOT_TOKEN` — падает с понятной ошибкой.

### Шаг 3. Логирование

- Настройка `logging` в stdout по формату из `spec.md` (раздел 4).
- Уровень из `config.log_level`.

**Проверка:** запуск `bot.py` печатает стартовую строку в нужном формате.

### Шаг 4. `bot.py` — запуск бота и `/start`-заглушка

- Создать `Bot`, `Dispatcher`.
- В `handlers.py` — роутер и хендлер `/start` с заглушкой:
  `«Здравствуйте! Бот скоро заработает.»` (текст заменится в 01_03).
- Зарегистрировать роутер в диспетчере.
- Запустить polling (`asyncio.run(main())`).
- Глобальный `dispatcher.errors`-хендлер: логирует `ERROR` + отвечает
  `«Что-то пошло не так, попробуйте позже.»`.

**Проверка:** `python bot.py` → бот онлайн → `/start` в Telegram → заглушка;
в stdout видны `INFO`-логи.

### Шаг 5. README

- Краткая инструкция: заполнить `.env`, `pip install -r requirements.txt`,
  `python bot.py`.

**Проверка:** README описывает запуск с нуля.

## Definition of Done

- `python bot.py` запускается без ошибок.
- `/start` отвечает заглушкой.
- Логи в stdout в формате из `spec.md`.
- `.env` не в git, `.env.example` — в git.
- `README.md` с инструкцией.
- Новых зависимостей сверх `spec.md` нет.
