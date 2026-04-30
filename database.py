"""SQLite storage for gym members."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from typing import Any, Generator

from paths import app_data_dir

# DB lives under data/ next to the script, or next to the frozen .exe
DB_DIR = os.path.join(str(app_data_dir()))
DB_PATH = os.path.join(DB_DIR, "members.db")


def ensure_data_dir() -> None:
    os.makedirs(DB_DIR, exist_ok=True)


@contextmanager
def get_conn() -> Generator[sqlite3.Connection, None, None]:
    ensure_data_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                member_id TEXT NOT NULL UNIQUE,
                address TEXT,
                join_date TEXT,
                photo_path TEXT
            )
            """
        )


def get_member(member_pk: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        cur = conn.execute(
            """
            SELECT id, name, member_id, address, join_date, photo_path
            FROM members WHERE id = ?
            """,
            (member_pk,),
        )
        row = cur.fetchone()
        return dict(row) if row else None


def add_member(
    name: str,
    member_id: str,
    address: str,
    join_date: date | None,
    photo_path: str | None,
) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO members (name, member_id, address, join_date, photo_path)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                name.strip(),
                member_id.strip(),
                address.strip() or None,
                join_date.isoformat() if join_date else None,
                photo_path,
            ),
        )
        return int(cur.lastrowid or 0)


def update_member(
    member_pk: int,
    name: str,
    member_id: str,
    address: str,
    join_date: date | None,
    photo_path: str | None,
) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE members
            SET name = ?, member_id = ?, address = ?, join_date = ?, photo_path = ?
            WHERE id = ?
            """,
            (
                name.strip(),
                member_id.strip(),
                address.strip() or None,
                join_date.isoformat() if join_date else None,
                photo_path,
                member_pk,
            ),
        )


def search_members(q: str) -> list[dict[str, Any]]:
    """Search all text fields; empty query returns all."""
    with get_conn() as conn:
        if not q or not q.strip():
            cur = conn.execute(
                "SELECT id, name, member_id, address, join_date, photo_path "
                "FROM members ORDER BY name COLLATE NOCASE"
            )
        else:
            # Substring match, case-insensitive. CAST(member_id AS TEXT) avoids SQLite
            # affinity quirks where LIKE on member_id failed to match for some values.
            needle = q.strip().lower()
            cur = conn.execute(
                """
                SELECT id, name, member_id, address, join_date, photo_path
                FROM members
                WHERE instr(lower(ifnull(name, '')), ?) > 0
                   OR instr(lower(cast(member_id AS text)), ?) > 0
                   OR instr(lower(ifnull(address, '')), ?) > 0
                   OR instr(lower(ifnull(join_date, '')), ?) > 0
                   OR (
                        join_date IS NOT NULL
                        AND LENGTH(join_date) >= 10
                        AND instr(
                            lower(
                                SUBSTR(join_date, 9, 2) || '-' || SUBSTR(join_date, 6, 2)
                                || '-' || SUBSTR(join_date, 1, 4)
                            ),
                            ?
                        ) > 0
                      )
                ORDER BY name COLLATE NOCASE
                """,
                (needle, needle, needle, needle, needle),
            )
        return [dict(row) for row in cur.fetchall()]


def delete_member(member_pk: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM members WHERE id = ?", (member_pk,))
