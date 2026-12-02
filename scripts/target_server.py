#!/usr/bin/env python3
"""Lab 專用請求紀錄端點（只綁 127.0.0.1）。

用法：python3 -I target_server.py <port> <www_dir> <log_file>
- 任何方法（GET/POST/PUT/DELETE/PATCH/HEAD/OPTIONS）都會把 method、path、header、body 記到 log。
- 回應：<www_dir> 下對應路徑的檔案（不含 query）；找不到就回 200 "ok"。
- 特殊路徑：/__redirect?to=<url> → 302 到 <url>（測轉址繞過）；/__status/<code> → 回指定狀態碼；
  /__sleep/<秒> → 延遲後回應（測時間 oracle）。
"""
import datetime
import http.server
import mimetypes
import os
import socketserver
import sys
import time
import urllib.parse

PORT = int(sys.argv[1])
WWW = os.path.realpath(sys.argv[2])
LOG = sys.argv[3]
MAX_BODY = 1 << 20


class H(http.server.BaseHTTPRequestHandler):
    server_version = "lab-target"
    sys_version = ""

    def log_message(self, *a):
        pass

    def _record(self, body):
        with open(LOG, "a") as f:
            f.write("=== %s %s %s from %s\n" % (datetime.datetime.now().isoformat(), self.command, self.path, self.client_address[0]))
            for k, v in self.headers.items():
                f.write("HDR %s: %s\n" % (k, v))
            if body:
                f.write("BODY %s\n" % body.decode("utf-8", "replace"))

    def _send(self, code, body=b"", ctype="text/plain", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _handle(self):
        n = min(int(self.headers.get("Content-Length") or 0), MAX_BODY)
        body = self.rfile.read(n) if n else b""
        self._record(body)
        u = urllib.parse.urlsplit(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/__redirect" and q.get("to"):
            return self._send(302, extra={"Location": q["to"][0]})
        if u.path.startswith("/__status/"):
            return self._send(int(u.path.rsplit("/", 1)[1] or 200), b"status")
        if u.path.startswith("/__sleep/"):
            time.sleep(min(float(u.path.rsplit("/", 1)[1] or 0), 30))
            return self._send(200, b"slept")
        p = os.path.realpath(os.path.join(WWW, urllib.parse.unquote(u.path).lstrip("/")))
        if p.startswith(WWW + os.sep) and os.path.isfile(p):
            with open(p, "rb") as f:
                data = f.read()
            ctype = mimetypes.guess_type(p)[0] or "application/octet-stream"
            if p.endswith((".xml", ".rss")):
                ctype = "application/rss+xml"
            return self._send(200, data, ctype)
        return self._send(200, b"ok")

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = _handle


class S(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


with S(("127.0.0.1", PORT), H) as httpd:
    print("listening 127.0.0.1:%d www=%s log=%s" % (PORT, WWW, LOG), flush=True)
    httpd.serve_forever()
