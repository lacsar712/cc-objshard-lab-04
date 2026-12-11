# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import os

import tornado.ioloop
import tornado.web

from http_core import boot, handle

PORT = int(os.environ.get("OBJSHARD_PORT") or "15300")


class Bridge(tornado.web.RequestHandler):
    def set_default_headers(self) -> None:
        self.set_header("X-Lab", "objshard")

    def _dispatch(self) -> None:
        try:
            path = self.request.path or "/"
            if self.request.query:
                path = path + "?" + self.request.query
            body = None
            if self.request.method == "POST":
                raw = self.request.body or b""
                if raw:
                    try:
                        body = json.loads(raw.decode("utf-8"))
                    except Exception:
                        body = {}
                else:
                    body = {}
            cookies = {key: morsel.value for key, morsel in self.request.cookies.items()}
            headers = {key: value for key, value in self.request.headers.items()}
            status, payload, ctype, set_cookie, clear_cookie, redir = handle(
                self.request.method, path, body, cookies, headers
            )
            if redir:
                self.redirect(redir)
                return
            self.set_status(int(status))
            if ctype:
                self.set_header("Content-Type", ctype)
            if set_cookie:
                self.set_cookie(set_cookie[0], set_cookie[1], httponly=True, path="/", expires_days=0.5)
            if clear_cookie:
                self.clear_cookie(clear_cookie, path="/")
            self.write(payload)
        except Exception as exc:
            self.set_status(500)
            self.set_header("Content-Type", "text/plain; charset=utf-8")
            self.write(("服务异常：" + str(exc)).encode("utf-8"))

    def get(self) -> None:
        self._dispatch()

    def post(self) -> None:
        self._dispatch()


def main() -> None:
    boot()
    app = tornado.web.Application([(r"/.*", Bridge), (r"/", Bridge)])
    app.listen(PORT, address="0.0.0.0")
    tornado.ioloop.IOLoop.current().start()


if __name__ == "__main__":
    main()
