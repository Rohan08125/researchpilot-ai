"""SQLite session snapshots, written atomically by the workflow observer."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi.encoders import jsonable_encoder

from src.state import Request, State


class Sessions:
    def __init__(self, path: str):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db, db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY, created TEXT NOT NULL, objective TEXT NOT NULL,
                mode TEXT NOT NULL, status TEXT NOT NULL, snapshot TEXT, error TEXT
            )""")

    def connect(self):
        db = sqlite3.connect(self.path, timeout=2)
        db.row_factory = sqlite3.Row
        return db

    def create(self, request: Request, mode: str) -> str:
        session_id = uuid4().hex
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO sessions VALUES (?, ?, ?, ?, 'queued', NULL, NULL)",
                       (session_id, datetime.now(timezone.utc).isoformat(), request.objective, mode))
        return session_id

    def update(self, session_id: str, status: str, state: State | None = None,
               error: str | None = None) -> None:
        snapshot = json.dumps(jsonable_encoder(state)) if state is not None else None
        with closing(self.connect()) as db, db:
            db.execute("UPDATE sessions SET status=?, snapshot=coalesce(?, snapshot), error=? WHERE id=?",
                       (status, snapshot, error, session_id))

    def get(self, session_id: str) -> dict | None:
        with closing(self.connect()) as db:
            row = db.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["snapshot"] = json.loads(result["snapshot"]) if result["snapshot"] else None
        return result

    def list(self, limit: int) -> list[dict]:
        with closing(self.connect()) as db:
            return [dict(row) for row in db.execute(
                "SELECT id, created, objective, mode, status FROM sessions ORDER BY created DESC LIMIT ?",
                (limit,))]

    def delete(self, session_id: str) -> bool:
        with closing(self.connect()) as db, db:
            return bool(db.execute("DELETE FROM sessions WHERE id=? AND status NOT IN ('queued','running')",
                                   (session_id,)).rowcount)

    def recover(self) -> None:
        with closing(self.connect()) as db, db:
            db.execute("UPDATE sessions SET status='failed', error='Worker stopped before completion.' "
                       "WHERE status IN ('running', 'queued')")
