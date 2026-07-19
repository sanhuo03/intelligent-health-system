import sqlite3
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from chainlit.data import BaseDataLayer
from chainlit.types import (
    Feedback, PaginatedResponse, ThreadDict, PageInfo, ThreadFilter
)
from chainlit.user import PersistedUser


DB_PATH = ".chainlit/history.db"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db():
    with _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            identifier TEXT UNIQUE NOT NULL,
            metadata TEXT DEFAULT '{}',
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS threads (
            id TEXT PRIMARY KEY,
            user_id TEXT,
            name TEXT,
            metadata TEXT DEFAULT '{}',
            tags TEXT DEFAULT '[]',
            created_at TEXT,
            deleted INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS steps (
            id TEXT PRIMARY KEY,
            thread_id TEXT NOT NULL,
            name TEXT,
            type TEXT,
            output TEXT DEFAULT '',
            metadata TEXT DEFAULT '{}',
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS feedbacks (
            id TEXT PRIMARY KEY,
            step_id TEXT,
            value INTEGER,
            comment TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS elements (
            id TEXT PRIMARY KEY,
            thread_id TEXT,
            type TEXT,
            name TEXT,
            url TEXT,
            content BLOB,
            mime TEXT,
            metadata TEXT DEFAULT '{}'
        );
        """)


_init_db()


class SQLiteDataLayer(BaseDataLayer):

    async def get_user(self, identifier: str) -> Optional[PersistedUser]:
        with _conn() as c:
            row = c.execute(
                "SELECT * FROM users WHERE identifier=?", (identifier,)
            ).fetchone()
        if not row:
            return None
        return PersistedUser(
            id=row["id"],
            identifier=row["identifier"],
            metadata=json.loads(row["metadata"] or "{}"),
            createdAt=row["created_at"],
        )

    async def create_user(self, user) -> Optional[PersistedUser]:
        uid = str(uuid.uuid4())
        now = _now()
        with _conn() as c:
            c.execute(
                "INSERT OR IGNORE INTO users (id,identifier,metadata,created_at) VALUES (?,?,?,?)",
                (uid, user.identifier, json.dumps(getattr(user, "metadata", {}) or {}), now),
            )
            row = c.execute(
                "SELECT * FROM users WHERE identifier=?", (user.identifier,)
            ).fetchone()
        return PersistedUser(
            id=row["id"],
            identifier=row["identifier"],
            metadata=json.loads(row["metadata"] or "{}"),
            createdAt=row["created_at"],
        )

    async def update_thread(
        self,
        thread_id: str,
        name: Optional[str] = None,
        user_id: Optional[str] = None,
        metadata: Optional[Dict] = None,
        tags: Optional[List[str]] = None,
    ):
        with _conn() as c:
            row = c.execute("SELECT * FROM threads WHERE id=?", (thread_id,)).fetchone()
            if row:
                c.execute(
                    "UPDATE threads SET name=COALESCE(?,name), user_id=COALESCE(?,user_id),"
                    " metadata=COALESCE(?,metadata), tags=COALESCE(?,tags) WHERE id=?",
                    (
                        name,
                        user_id,
                        json.dumps(metadata) if metadata is not None else None,
                        json.dumps(tags) if tags is not None else None,
                        thread_id,
                    ),
                )
            else:
                c.execute(
                    "INSERT INTO threads (id,user_id,name,metadata,tags,created_at) VALUES (?,?,?,?,?,?)",
                    (
                        thread_id,
                        user_id,
                        name or "新对话",
                        json.dumps(metadata or {}),
                        json.dumps(tags or []),
                        _now(),
                    ),
                )

    async def get_thread(self, thread_id: str) -> Optional[ThreadDict]:
        with _conn() as c:
            row = c.execute(
                "SELECT * FROM threads WHERE id=? AND deleted=0", (thread_id,)
            ).fetchone()
            if not row:
                return None
            steps = c.execute(
                "SELECT * FROM steps WHERE thread_id=? ORDER BY created_at", (thread_id,)
            ).fetchall()
        return _thread_dict(row, steps)

    async def get_thread_author(self, thread_id: str) -> str:
        with _conn() as c:
            row = c.execute(
                "SELECT user_id FROM threads WHERE id=?", (thread_id,)
            ).fetchone()
        return row["user_id"] if row else ""

    async def delete_thread(self, thread_id: str):
        with _conn() as c:
            c.execute("UPDATE threads SET deleted=1 WHERE id=?", (thread_id,))

    async def list_threads(
        self, pagination, filters: ThreadFilter
    ) -> PaginatedResponse[ThreadDict]:
        user_id = getattr(filters, "userId", None) or getattr(filters, "user_id", None)
        with _conn() as c:
            rows = c.execute(
                "SELECT * FROM threads WHERE user_id=? AND deleted=0 ORDER BY created_at DESC LIMIT 30",
                (user_id,),
            ).fetchall()
            result = []
            for row in rows:
                steps = c.execute(
                    "SELECT * FROM steps WHERE thread_id=? ORDER BY created_at", (row["id"],)
                ).fetchall()
                result.append(_thread_dict(row, steps))
        return PaginatedResponse(
            data=result,
            pageInfo=PageInfo(hasNextPage=False, startCursor=None, endCursor=None),
        )

    async def create_step(self, step_dict: Dict):
        with _conn() as c:
            c.execute(
                "INSERT OR REPLACE INTO steps (id,thread_id,name,type,output,metadata,created_at)"
                " VALUES (?,?,?,?,?,?,?)",
                (
                    step_dict.get("id", str(uuid.uuid4())),
                    step_dict.get("threadId", ""),
                    step_dict.get("name", ""),
                    step_dict.get("type", ""),
                    step_dict.get("output", ""),
                    json.dumps(step_dict.get("metadata", {})),
                    step_dict.get("createdAt", _now()),
                ),
            )

    async def update_step(self, step_dict: Dict):
        await self.create_step(step_dict)

    async def delete_step(self, step_id: str):
        with _conn() as c:
            c.execute("DELETE FROM steps WHERE id=?", (step_id,))

    async def create_element(self, element):
        pass

    async def get_element(self, thread_id: str, element_id: str):
        return None

    async def delete_element(self, element_id: str, thread_id: Optional[str] = None):
        pass

    async def update_element(self, element):
        pass

    async def upsert_feedback(self, feedback: Feedback) -> str:
        fid = getattr(feedback, "id", None) or str(uuid.uuid4())
        with _conn() as c:
            c.execute(
                "INSERT OR REPLACE INTO feedbacks (id,step_id,value,comment,created_at) VALUES (?,?,?,?,?)",
                (
                    fid,
                    getattr(feedback, "forId", ""),
                    getattr(feedback, "value", 0),
                    getattr(feedback, "comment", ""),
                    _now(),
                ),
            )
        return fid

    async def delete_feedback(self, feedback_id: str) -> bool:
        with _conn() as c:
            c.execute("DELETE FROM feedbacks WHERE id=?", (feedback_id,))
        return True

    async def build_debug_url(self) -> str:
        return ""


def _thread_dict(row, steps) -> ThreadDict:
    return ThreadDict(
        id=row["id"],
        name=row["name"] or "新对话",
        userId=row["user_id"],
        userIdentifier=row["user_id"],
        metadata=json.loads(row["metadata"] or "{}"),
        tags=json.loads(row["tags"] or "[]"),
        createdAt=row["created_at"],
        steps=[_step_dict(s) for s in steps],
        elements=[],
    )


def _step_dict(row) -> Dict:
    return {
        "id": row["id"],
        "threadId": row["thread_id"],
        "name": row["name"],
        "type": row["type"],
        "output": row["output"],
        "metadata": json.loads(row["metadata"] or "{}"),
        "createdAt": row["created_at"],
    }
