import json
from datetime import datetime, timezone

import aiosqlite

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY,
    timezone    TEXT NOT NULL,
    survey_time TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS entries (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(user_id),
    date         TEXT NOT NULL,
    had_headache INTEGER NOT NULL,
    painkiller   INTEGER,
    duration     TEXT,
    location     TEXT,
    causes       TEXT,
    comment      TEXT,
    created_at   TEXT NOT NULL,
    UNIQUE(user_id, date)
);

CREATE INDEX IF NOT EXISTS idx_entries_user_id ON entries(user_id);
"""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def init_db(db_path: str) -> None:
    global _DB_PATH
    _DB_PATH = db_path
    async with aiosqlite.connect(db_path) as db:
        await db.executescript(SCHEMA)
        await db.commit()


async def get_user(user_id: int) -> dict | None:
    async with aiosqlite.connect(_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT user_id, timezone, survey_time, created_at "
            "FROM users WHERE user_id = ?",
            (user_id,),
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def create_user(user_id: int, timezone: str, survey_time: str) -> None:
    async with aiosqlite.connect(_DB_PATH) as db:
        await db.execute(
            "INSERT INTO users (user_id, timezone, survey_time, created_at) "
            "VALUES (?, ?, ?, ?)",
            (user_id, timezone, survey_time, _now_iso()),
        )
        await db.commit()


async def update_user_settings(
    user_id: int, timezone: str | None = None, survey_time: str | None = None
) -> None:
    sets: list[str] = []
    values: list[str] = []
    if timezone is not None:
        sets.append("timezone = ?")
        values.append(timezone)
    if survey_time is not None:
        sets.append("survey_time = ?")
        values.append(survey_time)
    if not sets:
        return
    values.append(str(user_id))
    async with aiosqlite.connect(_DB_PATH) as db:
        await db.execute(
            f"UPDATE users SET {', '.join(sets)} WHERE user_id = ?",
            values,
        )
        await db.commit()


async def get_all_users() -> list[dict]:
    async with aiosqlite.connect(_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT user_id, timezone, survey_time, created_at FROM users"
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def save_entry(
    user_id: int, date: str, had_headache: int, **details
) -> None:
    causes = details.get("causes")
    if causes is not None:
        causes = json.dumps(causes, ensure_ascii=False)

    columns = ["painkiller", "duration", "location", "causes", "comment"]
    values = {
        "painkiller": details.get("painkiller"),
        "duration": details.get("duration"),
        "location": details.get("location"),
        "causes": causes,
        "comment": details.get("comment"),
    }

    # Обновляем только переданные поля, чтобы не затирать уже записанные шаги.
    update_rows = ["had_headache = excluded.had_headache"]
    update_rows.extend(
        f"{column} = excluded.{column}"
        for column in columns
        if values[column] is not None
    )

    insert_values = (
        user_id,
        date,
        had_headache,
        values["painkiller"],
        values["duration"],
        values["location"],
        values["causes"],
        values["comment"],
        _now_iso(),
    )

    async with aiosqlite.connect(_DB_PATH) as db:
        await db.execute(
            "INSERT INTO entries "
            "(user_id, date, had_headache, painkiller, duration, location, causes, comment, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(user_id, date) DO UPDATE SET "
            + ", ".join(update_rows),
            insert_values,
        )
        await db.commit()


async def get_entry(user_id: int, date: str) -> dict | None:
    async with aiosqlite.connect(_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM entries WHERE user_id = ? AND date = ?",
            (user_id, date),
        )
        row = await cursor.fetchone()
        return _decode_entry(row) if row else None


async def get_entries_with_headache(user_id: int) -> list[dict]:
    async with aiosqlite.connect(_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM entries WHERE user_id = ? AND had_headache = 1 "
            "ORDER BY date DESC",
            (user_id,),
        )
        rows = await cursor.fetchall()
        return [_decode_entry(row) for row in rows]


def _decode_entry(row: aiosqlite.Row) -> dict:
    entry = dict(row)
    if entry.get("causes") is not None:
        entry["causes"] = json.loads(entry["causes"])
    return entry


_DB_PATH = "bot.db"
