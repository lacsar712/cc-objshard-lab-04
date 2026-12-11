# -*- coding: utf-8 -*-
from __future__ import annotations

import secrets

from db import connect, ensure_db

_SESSIONS: dict[str, dict] = {}
DEFAULT_PASS = "admin123"


def ensure_users() -> None:
    ensure_db()
    with connect() as conn:
        count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        if count:
            return
        conn.execute(
            "INSERT INTO users(username, password, role) VALUES (?,?,?)",
            ("admin", DEFAULT_PASS, "dispatcher"),
        )
        conn.execute(
            "INSERT INTO users(username, password, role) VALUES (?,?,?)",
            ("observer", DEFAULT_PASS, "observer"),
        )
        conn.commit()


def login(username: str, password: str) -> str | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT username, role, password FROM users WHERE username=?",
            (username,),
        ).fetchone()
    if not row or row["password"] != password:
        return None
    token = secrets.token_hex(16)
    _SESSIONS[token] = {"username": row["username"], "role": row["role"]}
    return token


def user_of(token: str | None) -> dict | None:
    if not token:
        return None
    return _SESSIONS.get(token)
