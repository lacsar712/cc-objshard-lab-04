# -*- coding: utf-8 -*-
def test_login_page_has_password_clue():
    from http_core import handle

    status, body, ctype, *_rest = handle("GET", "/login", None, {}, {})
    assert status == 200
    assert "html" in ctype
    text = body.decode("utf-8")
    assert "登录" in text
    assert "密码" in text
    assert "admin123" in text
    assert "os-top" not in text


def test_login_api_and_bucket_page(tmp_path, monkeypatch):
    monkeypatch.setenv("OBJSHARD_DATA", str(tmp_path / "http"))
    from http_core import boot, handle

    boot()
    status, body, _ctype, cookie, *_rest = handle(
        "POST",
        "/api/login",
        {"username": "admin", "password": "admin123"},
        {},
        {},
    )
    assert status == 200
    assert cookie and cookie[0] == "objshard_session"
    token = cookie[1]
    page_status, page, page_type, *_rest = handle(
        "GET",
        "/buckets.html",
        None,
        {"objshard_session": token},
        {},
    )
    assert page_status == 200
    assert "html" in page_type
    html = page.decode("utf-8")
    assert "os-top" in html
    assert "桶册登记" in html
    anon, _payload, _ctype, _c, _d, redir = handle("GET", "/parts.html", None, {}, {})
    assert anon == 302 and redir == "/login"
