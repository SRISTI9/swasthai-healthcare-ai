"""SQLite persistence layer for SwasthAI's demo-only health records."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

DB_PATH = Path("data/swasthai.db")


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db() -> None:
    with connection() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1), name TEXT, age INTEGER,
                emergency_contact TEXT, updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS medications (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, dose TEXT,
                schedule_time TEXT NOT NULL, start_date TEXT NOT NULL, notes TEXT,
                active INTEGER NOT NULL DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS medication_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT, medication_id INTEGER NOT NULL,
                taken_on TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('Taken','Skipped')),
                note TEXT, UNIQUE(medication_id, taken_on),
                FOREIGN KEY(medication_id) REFERENCES medications(id)
            );
            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT, recorded_on TEXT NOT NULL,
                steps INTEGER, sleep_hours REAL, water_litres REAL, weight_kg REAL,
                mood INTEGER, note TEXT
            );
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT, metric TEXT NOT NULL, target REAL NOT NULL,
                unit TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1
            );
            """
        )


def rows(sql: str, params: tuple = ()) -> list[dict]:
    with connection() as con:
        return [dict(row) for row in con.execute(sql, params).fetchall()]


def execute(sql: str, params: tuple = ()) -> None:
    with connection() as con:
        con.execute(sql, params)


def clear_all() -> None:
    with connection() as con:
        for table in ("profile", "medications", "medication_logs", "metrics", "goals"):
            con.execute(f"DELETE FROM {table}")
