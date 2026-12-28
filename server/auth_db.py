"""User-scoped SQLite storage. Existing unfiled conversations remain accessible."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import sqlite3
import time
import uuid

import bcrypt
import config

DB_PATH = Path(os.getenv("AUTH_DB_PATH", str(config.INDEX_PATH / "users.db")))


@contextmanager
def database():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        with conn:
            yield conn
    finally:
        conn.close()


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with database() as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            expires_at TEXT NOT NULL)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS matters (
            id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            name TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '')""")
        conn.execute("""CREATE TABLE IF NOT EXISTS chats (
            id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL, messages TEXT NOT NULL, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        if "matter_id" not in {row["name"] for row in conn.execute("PRAGMA table_info(chats)")}:
            conn.execute("ALTER TABLE chats ADD COLUMN matter_id TEXT REFERENCES matters(id) ON DELETE CASCADE")
        conn.execute("CREATE INDEX IF NOT EXISTS chats_owner ON chats(user_id, matter_id, updated_at)")
        conn.execute("CREATE INDEX IF NOT EXISTS matters_owner ON matters(user_id)")
        conn.execute("""CREATE TABLE IF NOT EXISTS matter_tasks (
            id TEXT PRIMARY KEY, matter_id TEXT NOT NULL REFERENCES matters(id) ON DELETE CASCADE,
            title TEXT NOT NULL, due_date TEXT, completed INTEGER NOT NULL DEFAULT 0)""")
        conn.execute("CREATE INDEX IF NOT EXISTS tasks_by_matter ON matter_tasks(matter_id, due_date)")
        conn.execute("""CREATE TABLE IF NOT EXISTS memo_revisions (
            chat_id TEXT NOT NULL REFERENCES chats(id) ON DELETE CASCADE, version INTEGER NOT NULL,
            content TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(chat_id,version))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS request_limits (
            bucket TEXT PRIMARY KEY, expires INTEGER NOT NULL, count INTEGER NOT NULL)""")
        for table in ("chats", "matters"):
            if "archived" not in {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN archived INTEGER NOT NULL DEFAULT 0")
        if "intake" not in {r["name"] for r in conn.execute("PRAGMA table_info(matters)")}:
            conn.execute("ALTER TABLE matters ADD COLUMN intake TEXT NOT NULL DEFAULT '{}'")
        if "pinned" not in {r["name"] for r in conn.execute("PRAGMA table_info(chats)")}:
            conn.execute("ALTER TABLE chats ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")
        if "revision" not in {r["name"] for r in conn.execute("PRAGMA table_info(chats)")}:
            conn.execute("ALTER TABLE chats ADD COLUMN revision INTEGER NOT NULL DEFAULT 1")
        if "session_id" not in {r["name"] for r in conn.execute("PRAGMA table_info(sessions)")}:
            conn.execute("ALTER TABLE sessions ADD COLUMN session_id TEXT")
            conn.execute("UPDATE sessions SET session_id=lower(hex(randomblob(16)))")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS session_ids ON sessions(session_id)")
        conn.execute("""CREATE TABLE IF NOT EXISTS saved_citations (
            id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            citation_id TEXT NOT NULL, matter_id TEXT REFERENCES matters(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        conn.execute("""CREATE UNIQUE INDEX IF NOT EXISTS unique_saved_citation
            ON saved_citations(user_id, citation_id, coalesce(matter_id,''))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS corrections (
            id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            category TEXT NOT NULL, citation_id TEXT, comment TEXT, consent INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'submitted', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")


def allow_request(key, limit, window):
    """Share limits across threads and workers using a bounded SQLite time window."""
    now = int(time.time())
    bucket = hashlib.sha256(key.encode()).hexdigest()
    with database() as conn:
        conn.execute("DELETE FROM request_limits WHERE expires <= ?", (now,))
        cursor = conn.execute("""INSERT INTO request_limits VALUES (?, ?, 1)
            ON CONFLICT(bucket) DO UPDATE SET count = count + 1 WHERE count < ?""",
            (bucket, now + window, limit))
        return cursor.rowcount == 1


def create_user(username, password):
    username = username.strip()
    encoded = password.encode("utf-8")
    if not username or len(username) > 254 or len(password) < 8 or len(encoded) > 72:
        return None
    hashed = bcrypt.hashpw(encoded, bcrypt.gensalt()).decode()
    with database() as conn:
        cursor = conn.execute("""INSERT INTO users(username,password_hash) VALUES (?,?)
            ON CONFLICT(username) DO NOTHING""", (username, hashed))
        return cursor.lastrowid if cursor.rowcount else None


def authenticate_user(username, password):
    encoded = password.encode("utf-8")
    with database() as conn:
        row = conn.execute("SELECT id, username, password_hash FROM users WHERE username = ?", (username,)).fetchone()
    if row and len(encoded) <= 72 and bcrypt.checkpw(encoded, row["password_hash"].encode()):
        return {"id": row["id"], "username": row["username"]}, None
    return None, "Invalid credentials"


def _token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user_id):
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    with database() as conn:
        conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now.isoformat(),))
        conn.execute("INSERT INTO sessions(token_hash,user_id,expires_at,session_id) VALUES (?, ?, ?, ?)",
                     (_token_hash(token), user_id, (now + timedelta(days=7)).isoformat(), uuid.uuid4().hex))
    return token


def revoke_session(token):
    with database() as conn:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))


def validate_session(token):
    if not token:
        return None
    with database() as conn:
        row = conn.execute("SELECT user_id FROM sessions WHERE token_hash = ? AND expires_at > ?",
                           (_token_hash(token), datetime.now(timezone.utc).isoformat())).fetchone()
        return row["user_id"] if row else None


def get_user(user_id):
    with database() as conn:
        row = conn.execute("SELECT id, username FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


def _decode_matter(row):
    fields = dict(row)
    intake = json.loads(fields.pop("intake"))
    return {**fields, "archived": bool(fields["archived"]), **intake}


def create_matter(user_id, name, notes, intake=None):
    matter_id = str(uuid.uuid4())
    with database() as conn:
        conn.execute("INSERT INTO matters(id,user_id,name,notes,intake) VALUES (?, ?, ?, ?, ?)",
                     (matter_id, user_id, name, notes, json.dumps(intake or {})))
    return {"id": matter_id, "name": name, "notes": notes, "archived": False, **(intake or {})}


def get_matters(user_id, archived=False):
    with database() as conn:
        return [_decode_matter(row) for row in conn.execute(
            "SELECT id,name,notes,archived,intake FROM matters WHERE user_id = ? AND archived = ? ORDER BY rowid", (user_id, archived))]


def get_matter(matter_id, user_id):
    with database() as conn:
        row = conn.execute("SELECT id,name,notes,archived,intake FROM matters WHERE id = ? AND user_id = ?", (matter_id, user_id)).fetchone()
        return _decode_matter(row) if row else None


def update_matter(matter_id, user_id, name, notes, archived=None, intake=None):
    with database() as conn:
        cursor = conn.execute("""UPDATE matters SET name=COALESCE(?, name), notes=COALESCE(?, notes),
            archived=COALESCE(?,archived),intake=json_patch(intake,?) WHERE id = ? AND user_id = ?""",
            (name, notes, archived, json.dumps(intake or {}), matter_id, user_id))
        if cursor.rowcount:
            return _decode_matter(conn.execute("SELECT id,name,notes,archived,intake FROM matters WHERE id = ? AND user_id = ?",
                                     (matter_id, user_id)).fetchone())
        return None


def delete_matter(matter_id, user_id):
    with database() as conn:
        return conn.execute("DELETE FROM matters WHERE id = ? AND user_id = ?", (matter_id, user_id)).rowcount > 0


class ChatConflict(Exception):
    pass


def save_chat(chat_id, user_id, title, messages, matter_id=None, expected_revision=None):
    with database() as conn:
        if expected_revision is not None:
            conn.execute("BEGIN IMMEDIATE")
            current = conn.execute("SELECT revision FROM chats WHERE id=? AND user_id=? AND matter_id IS ?",
                                   (chat_id, user_id, matter_id)).fetchone()
            if current is None and expected_revision != 0:
                return None
            if current is not None and current["revision"] != expected_revision:
                raise ChatConflict
        cursor = conn.execute("""INSERT INTO chats(id,user_id,title,messages,matter_id)
            SELECT ?,?,?,?,? WHERE ? IS NULL OR EXISTS(SELECT 1 FROM matters WHERE id = ? AND user_id = ?)
            ON CONFLICT(id) DO UPDATE SET title=excluded.title, messages=excluded.messages,
                updated_at=CURRENT_TIMESTAMP,revision=chats.revision+1
            WHERE chats.user_id=excluded.user_id AND chats.matter_id IS excluded.matter_id""",
            (chat_id, user_id, title, json.dumps(messages), matter_id, matter_id, matter_id, user_id))
        if cursor.rowcount:
            return conn.execute("SELECT revision FROM chats WHERE id=? AND user_id=?", (chat_id, user_id)).fetchone()[0]


def _decode_chat(row):
    return {**dict(row), "pinned": bool(row["pinned"]), "archived": bool(row["archived"]), "messages": json.loads(row["messages"])}


def get_user_chats(user_id, matter_id=None, archived=False):
    with database() as conn:
        return [_decode_chat(row) for row in conn.execute("""SELECT id,title,messages,matter_id,updated_at,archived,pinned,revision
            FROM chats WHERE user_id = ? AND matter_id IS ? AND archived = ? ORDER BY pinned DESC, updated_at DESC, rowid DESC""",
            (user_id, matter_id, archived))]


def search_history(user_id, matter_id, archived, query, offset, limit):
    """Return one page of titles. Do not ship all messages to populate navigation."""
    needle=query.strip().casefold()
    with database() as conn:
        conn.create_function("fold_text",1,lambda s: s.casefold() if isinstance(s,str) else "")
        results=conn.execute("""
            SELECT c.id,c.title,c.updated_at,c.pinned
            FROM chats AS c
            WHERE c.user_id=? AND c.matter_id IS ? AND c.archived=?
              AND (?='' OR instr(fold_text(c.title),?)>0 OR EXISTS (
                SELECT 1 FROM json_each(c.messages) AS m
                WHERE m.type='object' AND instr(fold_text(json_extract(m.value,'$.content')),?)>0
              ))
            ORDER BY c.pinned DESC,c.updated_at DESC,c.rowid DESC LIMIT ? OFFSET ?
        """,(user_id,matter_id,archived,needle,needle,needle,limit+1,offset)).fetchall()
        return {"chats":[{**dict(r),"pinned":bool(r["pinned"])} for r in results[:limit]],
                "has_more":len(results)>limit}


def get_chat(chat_id, user_id):
    with database() as conn:
        row = conn.execute("SELECT id,title,messages,matter_id,updated_at,archived,pinned,revision FROM chats WHERE id = ? AND user_id = ?",
                           (chat_id, user_id)).fetchone()
        return _decode_chat(row) if row else None


def delete_chat(chat_id, user_id):
    with database() as conn:
        return conn.execute("DELETE FROM chats WHERE id = ? AND user_id = ?", (chat_id, user_id)).rowcount > 0


def list_sessions(user_id, current_token):
    with database() as conn:
        rows = conn.execute("""SELECT session_id AS id, expires_at, token_hash = ? AS current
            FROM sessions WHERE user_id = ? AND expires_at > ? ORDER BY expires_at DESC""",
            (_token_hash(current_token), user_id, datetime.now(timezone.utc).isoformat()))
        return [{**dict(r), "current": bool(r["current"])} for r in rows]


def remove_session(session_id, user_id):
    with database() as conn:
        return bool(conn.execute("DELETE FROM sessions WHERE session_id=? AND user_id=?", (session_id, user_id)).rowcount)


def update_chat(chat_id, user_id, title, archived, pinned=None):
    with database() as conn:
        cursor = conn.execute("""UPDATE chats SET title=coalesce(?,title), archived=coalesce(?,archived), pinned=coalesce(?,pinned),
            updated_at=CURRENT_TIMESTAMP,revision=revision+1 WHERE id=? AND user_id=?""", (title, archived, pinned, chat_id, user_id))
        if cursor.rowcount:
            return _decode_chat(conn.execute("""SELECT id,title,messages,matter_id,updated_at,archived,pinned,revision
                FROM chats WHERE id=? AND user_id=?""", (chat_id, user_id)).fetchone())


def save_citation(user_id, citation_id, matter_id):
    with database() as conn:
        conn.execute("""INSERT INTO saved_citations(id,user_id,citation_id,matter_id)
            SELECT ?,?,?,? WHERE ? IS NULL OR EXISTS (SELECT 1 FROM matters WHERE id=? AND user_id=?)
            ON CONFLICT DO NOTHING""",
            (uuid.uuid4().hex, user_id, citation_id, matter_id, matter_id, matter_id, user_id))
        row = conn.execute("""SELECT id,citation_id,matter_id,created_at FROM saved_citations
            WHERE user_id=? AND citation_id=? AND matter_id IS ?""", (user_id, citation_id, matter_id)).fetchone()
        return dict(row) if row else None


def list_saved(user_id):
    with database() as conn:
        return [dict(r) for r in conn.execute("""SELECT id,citation_id,matter_id,created_at
            FROM saved_citations WHERE user_id=? ORDER BY rowid DESC""", (user_id,))]


def remove_saved(saved_id, user_id):
    with database() as conn:
        return bool(conn.execute("DELETE FROM saved_citations WHERE id=? AND user_id=?", (saved_id, user_id)).rowcount)


def save_correction(user_id, category, citation_id, comment, consent):
    correction_id = uuid.uuid4().hex
    with database() as conn:
        conn.execute("""INSERT INTO corrections(id,user_id,category,citation_id,comment,consent)
            VALUES (?,?,?,?,?,?)""", (correction_id, user_id, category, citation_id, comment, consent))
    return {"id": correction_id, "status": "submitted"}


def list_corrections(user_id):
    with database() as conn:
        return [dict(r) for r in conn.execute("""SELECT id,category,citation_id,comment,status,created_at
            FROM corrections WHERE user_id=? ORDER BY rowid DESC""", (user_id,))]


def dashboard(user_id):
    with database() as conn:
        conn.execute("BEGIN")
        matters = conn.execute("""SELECT id,name FROM matters WHERE user_id=? AND archived=0
            ORDER BY rowid DESC LIMIT 5""", (user_id,)).fetchall()
        chats = conn.execute("""SELECT c.id,c.title,c.matter_id,c.updated_at FROM chats c
            LEFT JOIN matters m ON m.id=c.matter_id WHERE c.user_id=? AND c.archived=0
            AND (c.matter_id IS NULL OR (m.user_id=? AND m.archived=0))
            ORDER BY c.updated_at DESC,c.rowid DESC LIMIT 5""", (user_id, user_id)).fetchall()
        count = conn.execute("SELECT count(*) FROM saved_citations WHERE user_id=?", (user_id,)).fetchone()[0]
        return {"matters": list(map(dict, matters)), "chats": list(map(dict, chats)), "saved_count": count}
