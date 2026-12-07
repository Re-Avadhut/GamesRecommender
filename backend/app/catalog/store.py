"""SQLite storage for raw Steam data. Parsing happens on load, so improving the
parser never requires downloading again."""

import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "games.db"

SCHEMA = """CREATE TABLE IF NOT EXISTS apps (
    appid INTEGER PRIMARY KEY,
    positive INTEGER NOT NULL,
    negative INTEGER NOT NULL,
    fetched_at REAL NOT NULL,
    detail TEXT  -- JSON, or NULL when Steam has no store page for it
)"""


def connect(path: Path = DB_PATH) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=30)
    db.execute(SCHEMA)
    return db


def save(db, appid: int, positive: int, negative: int, detail: dict | None) -> None:
    with db:
        db.execute(
            "INSERT OR REPLACE INTO apps VALUES (?, ?, ?, ?, ?)",
            (appid, positive, negative, time.time(), json.dumps(detail) if detail else None),
        )


def update_reviews(db, appid: int, positive: int, negative: int) -> None:
    with db:
        db.execute("UPDATE apps SET positive=?, negative=? WHERE appid=?", (positive, negative, appid))


def fetched_times(db) -> dict[int, float]:
    return dict(db.execute("SELECT appid, fetched_at FROM apps"))


def load(path: Path = DB_PATH) -> list[tuple[int, int, int, float, dict]]:
    """(appid, positive, negative, fetched_at, detail) for every app with a store page."""
    if not path.exists():
        return []
    with closing(connect(path)) as db:
        rows = db.execute("SELECT * FROM apps WHERE detail IS NOT NULL").fetchall()
    return [(a, p, n, t, json.loads(d)) for a, p, n, t, d in rows]
