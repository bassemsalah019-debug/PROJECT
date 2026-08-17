"""SQLite persistence (stdlib sqlite3, thread-safe helpers).

Stores uploads, prediction jobs, prediction results, and an application log.
Kept intentionally small: heavy artifacts (seismic/prob volumes) live on disk
as .npy under data/results/<job_id>/ — the DB only keeps metadata + paths.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from .settings import DB_PATH

_LOCK = threading.Lock()

_SCHEMA = """
CREATE TABLE IF NOT EXISTS uploads (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    path TEXT NOT NULL,
    fmt TEXT,
    size_bytes INTEGER,
    shape TEXT,
    dtype TEXT,
    created_at REAL
);
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    upload_id TEXT,
    filename TEXT,
    status TEXT NOT NULL,          -- queued|running|done|error
    progress REAL DEFAULT 0,
    message TEXT,
    params TEXT,
    result_dir TEXT,
    created_at REAL,
    updated_at REAL,
    runtime_s REAL,
    device TEXT
);
CREATE TABLE IF NOT EXISTS results (
    job_id TEXT PRIMARY KEY,
    stats TEXT,                    -- JSON blob of statistics
    shape TEXT,
    created_at REAL
);
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    level TEXT,
    event TEXT,
    detail TEXT,
    ts REAL
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""


def set_setting(key: str, value: str) -> None:
    with _LOCK, _conn() as c:
        c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, value))


def get_setting(key: str, default: str | None = None) -> str | None:
    with _LOCK, _conn() as c:
        row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db() -> None:
    with _LOCK, _conn() as c:
        c.executescript(_SCHEMA)


def new_id(prefix: str = "") -> str:
    return f"{prefix}{uuid.uuid4().hex[:12]}"


def log(level: str, event: str, detail: str = "") -> None:
    try:
        with _LOCK, _conn() as c:
            c.execute(
                "INSERT INTO logs(level,event,detail,ts) VALUES(?,?,?,?)",
                (level, event, detail, time.time()),
            )
    except Exception:
        pass


# ---- uploads ---------------------------------------------------------------
def add_upload(uid: str, filename: str, path: str, fmt: str, size_bytes: int,
               shape: Any = None, dtype: str = "") -> None:
    with _LOCK, _conn() as c:
        c.execute(
            "INSERT OR REPLACE INTO uploads(id,filename,path,fmt,size_bytes,shape,dtype,created_at)"
            " VALUES(?,?,?,?,?,?,?,?)",
            (uid, filename, path, fmt, size_bytes,
             json.dumps(shape) if shape is not None else None, dtype, time.time()),
        )


def get_upload(uid: str) -> dict | None:
    with _LOCK, _conn() as c:
        row = c.execute("SELECT * FROM uploads WHERE id=?", (uid,)).fetchone()
        return dict(row) if row else None


# ---- jobs ------------------------------------------------------------------
def create_job(job_id: str, upload_id: str, filename: str, params: dict,
               result_dir: str) -> None:
    now = time.time()
    with _LOCK, _conn() as c:
        c.execute(
            "INSERT OR REPLACE INTO jobs(id,upload_id,filename,status,progress,message,"
            "params,result_dir,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (job_id, upload_id, filename, "queued", 0.0, "Queued",
             json.dumps(params), result_dir, now, now),
        )


def update_job(job_id: str, **fields: Any) -> None:
    if not fields:
        return
    fields["updated_at"] = time.time()
    cols = ", ".join(f"{k}=?" for k in fields)
    with _LOCK, _conn() as c:
        c.execute(f"UPDATE jobs SET {cols} WHERE id=?", (*fields.values(), job_id))


def get_job(job_id: str) -> dict | None:
    with _LOCK, _conn() as c:
        row = c.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        if d.get("params"):
            try:
                d["params"] = json.loads(d["params"])
            except Exception:
                pass
        return d


def list_jobs(limit: int = 50) -> list[dict]:
    with _LOCK, _conn() as c:
        rows = c.execute(
            "SELECT id,filename,status,progress,device,runtime_s,created_at,updated_at "
            "FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


# ---- results ---------------------------------------------------------------
def save_result(job_id: str, stats: dict, shape: Any) -> None:
    with _LOCK, _conn() as c:
        c.execute(
            "INSERT OR REPLACE INTO results(job_id,stats,shape,created_at) VALUES(?,?,?,?)",
            (job_id, json.dumps(stats), json.dumps(shape), time.time()),
        )


def get_result(job_id: str) -> dict | None:
    with _LOCK, _conn() as c:
        row = c.execute("SELECT * FROM results WHERE job_id=?", (job_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        for k in ("stats", "shape"):
            if d.get(k):
                try:
                    d[k] = json.loads(d[k])
                except Exception:
                    pass
        return d


def recent_logs(limit: int = 100) -> list[dict]:
    with _LOCK, _conn() as c:
        rows = c.execute(
            "SELECT level,event,detail,ts FROM logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


def counts() -> dict:
    with _LOCK, _conn() as c:
        def n(q: str) -> int:
            return int(c.execute(q).fetchone()[0])
        return {
            "uploads": n("SELECT COUNT(*) FROM uploads"),
            "jobs": n("SELECT COUNT(*) FROM jobs"),
            "jobs_done": n("SELECT COUNT(*) FROM jobs WHERE status='done'"),
            "jobs_running": n("SELECT COUNT(*) FROM jobs WHERE status IN ('running','queued')"),
        }
