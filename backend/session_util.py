# -*- coding: utf-8 -*-
from __future__ import annotations

from auth import user_of

COOKIE = "objshard_session"
TOKEN_HDR = "X-Objshard-Token"


def _norm_token(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, (list, tuple)):
        value = value[0] if value else None
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _token_from(request) -> str | None:
    try:
        cookies = request.cookies
        if hasattr(cookies, "get"):
            token = _norm_token(cookies.get(COOKIE))
            if token:
                return token
        if isinstance(cookies, dict):
            token = _norm_token(cookies.get(COOKIE))
            if token:
                return token
    except Exception:
        pass
    try:
        headers = request.headers
        if hasattr(headers, "get"):
            return _norm_token(headers.get(TOKEN_HDR) or headers.get(TOKEN_HDR.lower()))
    except Exception:
        pass
    return None


def current_user(request):
    return user_of(_token_from(request))


def require_login(request):
    user = current_user(request)
    if not user:
        raise PermissionError("未登录")
    return user


def require_write(request):
    user = require_login(request)
    if user.get("role") != "dispatcher":
        raise PermissionError("只读账号不可写")
    return user
