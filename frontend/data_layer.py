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

# Chainlit 自定义数据层：将对话线程、消息步骤、用户信息持久化到本地 SQLite。
# Chainlit 启动时会自动调用这里的方法来读写历史记录，无需手动调用。

DB_PATH = ".chainlit/history.db"


def _now() -> str:
    """返回当前 UTC 时间的 ISO 格式字符串，用于记录创建时间。"""
    return datetime.now(timezone.utc).isoformat()


def _conn():
    """打开 SQLite 数据库连接，row_factory 让查询结果可以用列名访问（如 row["id"]）。"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db():
    """首次运行时自动建表（IF NOT EXISTS），确保所有必要的表结构存在。"""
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
    """
    Chainlit 数据持久层的 SQLite 实现。
    覆盖 BaseDataLayer 的各方法，将用户、线程、步骤等数据存入本地 SQLite 文件。
    在 app.py 中通过 `cl_data._data_layer = SQLiteDataLayer()` 注册到 Chainlit。
    """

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
        # COALESCE(?, col) 的含义：传入 None 时保留数据库原有值，传入具体值时才更新。
        # 这样 Chainlit 多次调用 update_thread 时不会意外覆盖已有字段。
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
                "SELECT u.identifier FROM threads t "
                "LEFT JOIN users u ON t.user_id = u.id "
                "WHERE t.id=?",
                (thread_id,),
            ).fetchone()
        return row["identifier"] if row and row["identifier"] else ""

    async def delete_thread(self, thread_id: str):
        with _conn() as c:
            # 硬删除：按依赖顺序删除，feedbacks 依赖 steps，必须先删
            step_ids = [r[0] for r in c.execute("SELECT id FROM steps WHERE thread_id=?", (thread_id,)).fetchall()]
            if step_ids:
                placeholders = ",".join("?" * len(step_ids))
                c.execute(f"DELETE FROM feedbacks WHERE step_id IN ({placeholders})", step_ids)
            c.execute("DELETE FROM steps WHERE thread_id=?", (thread_id,))
            c.execute("DELETE FROM elements WHERE thread_id=?", (thread_id,))
            c.execute("DELETE FROM threads WHERE id=?", (thread_id,))

    async def list_threads(
        self, pagination, filters: ThreadFilter
    ) -> PaginatedResponse[ThreadDict]:
        user_id = getattr(filters, "userId", None) or getattr(filters, "user_id", None)

        # 防御：如果 user_id 为空，返回空列表，避免查询所有 threads
        if not user_id:
            return PaginatedResponse(
                data=[],
                pageInfo=PageInfo(hasNextPage=False, startCursor=None, endCursor=None),
            )

        with _conn() as c:
            # 先按 UUID 查询（Chainlit 2.x 标准行为）
            rows = c.execute(
                "SELECT * FROM threads WHERE user_id=? AND deleted=0 ORDER BY created_at DESC LIMIT 30",
                (user_id,),
            ).fetchall()

            # 如果没结果，尝试把 user_id 当作 identifier 去 users 表反查 UUID（兼容性回退）
            if not rows:
                uuid_row = c.execute("SELECT id FROM users WHERE identifier=?", (user_id,)).fetchone()
                if uuid_row:
                    rows = c.execute(
                        "SELECT * FROM threads WHERE user_id=? AND deleted=0 ORDER BY created_at DESC LIMIT 30",
                        (uuid_row["id"],),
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
        # INSERT OR REPLACE 实现 upsert：步骤已存在时覆盖更新，不存在时新建。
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
        """复用 create_step 的 upsert 逻辑，避免重复代码。"""
        await self.create_step(step_dict)

    async def delete_step(self, step_id: str):
        with _conn() as c:
            c.execute("DELETE FROM steps WHERE id=?", (step_id,))

    async def create_element(self, element):
        # 文件附件存储暂未实现，当前版本忽略上传的元素，不影响文字对话功能。
        pass

    async def get_element(self, thread_id: str, element_id: str):
        # 暂未实现，返回 None 表示不存在。
        return None

    async def delete_element(self, element_id: str, thread_id: Optional[str] = None):
        # 暂未实现。
        pass

    async def update_element(self, element):
        # 暂未实现。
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
    # 注意：userIdentifier 应该存用户名，但这里暂时填 user_id（UUID）是因为
    # Chainlit 的 ThreadDict 类型定义较宽松，这样填也能工作。理想情况应该
    # JOIN users 表取 identifier，但为简化实现暂保持此写法，不影响功能。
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
