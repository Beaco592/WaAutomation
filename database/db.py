import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Generator, Optional

from database.models import ExecutionRecord, MessageTemplate, Recipient

DEFAULT_SETTINGS: dict[str, str] = {
    "owner_phone": "",
    "interval_min_seconds": "20",
    "interval_max_seconds": "60",
    "random_interval": "0",
}


class Database:
    def __init__(self, db_path: Path | str | None = None) -> None:
        if db_path is None:
            db_path = Path(__file__).resolve().parent.parent / "data" / "app.db"
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS recipients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL DEFAULT '',
                    phone TEXT NOT NULL,
                    sort_order INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL DEFAULT '',
                    image_path TEXT,
                    wait_after_seconds INTEGER NOT NULL DEFAULT 5,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    sort_order INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS execution_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    total_contacts INTEGER NOT NULL DEFAULT 0,
                    completed_contacts INTEGER NOT NULL DEFAULT 0,
                    messages_sent INTEGER NOT NULL DEFAULT 0,
                    errors_count INTEGER NOT NULL DEFAULT 0,
                    log_text TEXT NOT NULL DEFAULT ''
                );
                """
            )
            for key, value in DEFAULT_SETTINGS.items():
                conn.execute(
                    "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                    (key, value),
                )

    def get_setting(self, key: str, default: str = "") -> str:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM settings WHERE key = ?", (key,)
            ).fetchone()
            return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO settings (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )

    def get_all_settings(self) -> dict[str, str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
            result = dict(DEFAULT_SETTINGS)
            result.update({row["key"]: row["value"] for row in rows})
            return result

    def count_recipients(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS c FROM recipients").fetchone()
            return int(row["c"])

    def list_recipients(self) -> list[Recipient]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM recipients ORDER BY sort_order, id"
            ).fetchall()
            return [
                Recipient(
                    id=row["id"],
                    name=row["name"] or "",
                    phone=row["phone"],
                    sort_order=row["sort_order"],
                )
                for row in rows
            ]

    def add_recipient(self, name: str, phone: str) -> Recipient:
        with self._connect() as conn:
            max_order = conn.execute(
                "SELECT COALESCE(MAX(sort_order), -1) AS m FROM recipients"
            ).fetchone()["m"]
            cur = conn.execute(
                "INSERT INTO recipients (name, phone, sort_order) VALUES (?, ?, ?)",
                (name.strip(), phone.strip(), int(max_order) + 1),
            )
            return Recipient(
                id=cur.lastrowid,
                name=name.strip(),
                phone=phone.strip(),
                sort_order=int(max_order) + 1,
            )

    def remove_recipient(self, recipient_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM recipients WHERE id = ?", (recipient_id,))

    def list_messages(self) -> list[MessageTemplate]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM messages ORDER BY sort_order, id LIMIT 4"
            ).fetchall()
            return [
                MessageTemplate(
                    id=row["id"],
                    text=row["text"] or "",
                    image_path=row["image_path"],
                    wait_after_seconds=row["wait_after_seconds"],
                    enabled=bool(row["enabled"]),
                    sort_order=row["sort_order"],
                )
                for row in rows
            ]

    def upsert_message(
        self,
        message_id: Optional[int],
        text: str,
        image_path: Optional[str],
        wait_after_seconds: int,
        enabled: bool,
        sort_order: int,
    ) -> MessageTemplate:
        with self._connect() as conn:
            if message_id is None:
                cur = conn.execute(
                    """
                    INSERT INTO messages
                    (text, image_path, wait_after_seconds, enabled, sort_order)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        text,
                        image_path,
                        wait_after_seconds,
                        int(enabled),
                        sort_order,
                    ),
                )
                message_id = cur.lastrowid
            else:
                conn.execute(
                    """
                    UPDATE messages SET
                        text = ?, image_path = ?, wait_after_seconds = ?,
                        enabled = ?, sort_order = ?
                    WHERE id = ?
                    """,
                    (
                        text,
                        image_path,
                        wait_after_seconds,
                        int(enabled),
                        sort_order,
                        message_id,
                    ),
                )
            row = conn.execute(
                "SELECT * FROM messages WHERE id = ?", (message_id,)
            ).fetchone()
            return MessageTemplate(
                id=row["id"],
                text=row["text"] or "",
                image_path=row["image_path"],
                wait_after_seconds=row["wait_after_seconds"],
                enabled=bool(row["enabled"]),
                sort_order=row["sort_order"],
            )

    def delete_message(self, message_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM messages WHERE id = ?", (message_id,))

    def ensure_message_slots(self, count: int = 4) -> list[MessageTemplate]:
        messages = self.list_messages()
        for i in range(len(messages), count):
            messages.append(
                self.upsert_message(
                    None,
                    "",
                    None,
                    5,
                    False,
                    i,
                )
            )
        return messages[:count]

    def save_execution_start(self, total_contacts: int) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO execution_history
                (started_at, total_contacts, completed_contacts, messages_sent, errors_count, log_text)
                VALUES (?, ?, 0, 0, 0, '')
                """,
                (datetime.now().isoformat(), total_contacts),
            )
            return int(cur.lastrowid)

    def update_execution(
        self,
        execution_id: int,
        completed: int,
        messages_sent: int,
        errors: int,
        log_text: str,
        finished: bool = False,
    ) -> None:
        with self._connect() as conn:
            finished_at: Optional[str] = datetime.now().isoformat() if finished else None
            if finished:
                conn.execute(
                    """
                    UPDATE execution_history SET
                        finished_at = ?, completed_contacts = ?, messages_sent = ?,
                        errors_count = ?, log_text = ?
                    WHERE id = ?
                    """,
                    (finished_at, completed, messages_sent, errors, log_text, execution_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE execution_history SET
                        completed_contacts = ?, messages_sent = ?,
                        errors_count = ?, log_text = ?
                    WHERE id = ?
                    """,
                    (completed, messages_sent, errors, log_text, execution_id),
                )

    def list_execution_history(self, limit: int = 20) -> list[ExecutionRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM execution_history
                ORDER BY id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [_row_to_execution(row) for row in rows]


def _row_to_execution(row: Any) -> ExecutionRecord:
    return ExecutionRecord(
        id=row["id"],
        started_at=datetime.fromisoformat(row["started_at"]),
        finished_at=(
            datetime.fromisoformat(row["finished_at"])
            if row["finished_at"]
            else None
        ),
        total_contacts=row["total_contacts"],
        completed_contacts=row["completed_contacts"],
        messages_sent=row["messages_sent"],
        errors_count=row["errors_count"],
        log_text=row["log_text"] or "",
    )
