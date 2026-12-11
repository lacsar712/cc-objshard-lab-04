# -*- coding: utf-8 -*-
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS bucket_book(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  bucket_code TEXT NOT NULL,
  region_code TEXT NOT NULL,
  quota_gb REAL NOT NULL,
  storage_class TEXT NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS shard_session(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_no TEXT NOT NULL,
  bucket_code TEXT NOT NULL,
  object_key TEXT NOT NULL,
  part_size REAL NOT NULL,
  declared_parts REAL NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS shard_part(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  part_no TEXT NOT NULL,
  session_no TEXT NOT NULL,
  byte_len REAL NOT NULL,
  body_md5 TEXT NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS etag_chain(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chain_no TEXT NOT NULL,
  session_no TEXT NOT NULL,
  part_count REAL NOT NULL,
  composite_etag TEXT NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS merge_complete(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  merge_no TEXT NOT NULL,
  chain_no TEXT NOT NULL,
  object_etag TEXT NOT NULL,
  merged_bytes REAL NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS lifecycle_policy(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  policy_no TEXT NOT NULL,
  bucket_code TEXT NOT NULL,
  abort_days REAL NOT NULL,
  expire_days REAL NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS outbound_sign(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  sign_no TEXT NOT NULL,
  merge_no TEXT NOT NULL,
  signer TEXT NOT NULL,
  ticket TEXT NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  actor TEXT,
  created_at TEXT,
  updated_at TEXT
);

CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT UNIQUE NOT NULL,
  password TEXT NOT NULL,
  role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  table_name TEXT,
  row_id INTEGER,
  action TEXT,
  detail TEXT,
  actor TEXT,
  created_at TEXT
);
"""


def data_dir() -> Path:
    return Path(os.environ.get("OBJSHARD_DATA") or "/data")


def db_path() -> Path:
    folder = data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "objshard.sqlite3"


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    return conn


def ensure_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def audit(table: str, row_id: int, action: str, detail: str, actor: str) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO audit_log(table_name, row_id, action, detail, actor, created_at) VALUES (?,?,?,?,?,?)",
            (table, row_id, action, detail, actor, now_iso()),
        )
        conn.commit()
