"""Single-process loopback HTTP app and transactional SQLite state."""
import argparse
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, HTTPServer

import feature
from common import Problem, require

ROOT = Path(__file__).resolve().parent
STATIC = {"/": ("index.html", "text/html"), "/static/app.js": ("app.js", "text/javascript"),
          "/static/style.css": ("style.css", "text/css"),
          "/static/bob-wordmark.webp": ("bob-wordmark.webp", "image/webp")}
PUBLIC_GET = frozenset(getattr(feature, "PUBLIC_GET", ()))
os.umask(0o077)


class Store:
    def __init__(self, path, synthetic=False):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK (id=1), body TEXT NOT NULL)")
            if db.execute("SELECT 1 FROM state").fetchone() is None:
                state = feature.initial()
                if synthetic:
                    state = json.loads((ROOT / "demo.json").read_text())
                if hasattr(feature, "prepare"):
                    feature.prepare(state)
                db.execute("INSERT INTO state VALUES (1, ?)", (json.dumps(state),))

    def run(self, operation, *, write=False):
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            if write:
                db.execute("BEGIN IMMEDIATE")
            state = json.loads(db.execute("SELECT body FROM state WHERE id=1").fetchone()[0])
            result = operation(state)
            if write:
                db.execute("UPDATE state SET body=? WHERE id=1", (json.dumps(state),))
            return result


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def log_message(self, *_args):
        # Keep credentials, opt-out tokens and participant fields out of logs.
        return

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")

    def reply(self, status, value, media="application/json", filename=None):
        if media == "application/json":
            value = json.dumps(value, ensure_ascii=True).encode()
        self.send_response(status)
        self.send_header("Content-Type", media)
        self.send_header("Content-Length", str(len(value)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
                         "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(value)

    def require_admin(self):
        supplied = self.headers.get("Authorization", "").encode()
        expected = ("Bearer " + self.server.token).encode()
        require(hmac.compare_digest(supplied, expected), "Operator key required", 401)

    def read_body(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise Problem("Invalid request length") from exc
        require(not self.headers.get("Transfer-Encoding"), "Chunked request unsupported", 415)
        require(0 < length <= 262144, "Invalid request size", 413)
        require(self.headers.get_content_type() == "application/json", "Use application/json", 415)
        return self.rfile.read(length)

    @staticmethod
    def decode(raw):
        data = json.loads(raw)
        require(isinstance(data, dict), "Send a JSON object")
        return data

    def route(self, method):
        self.close_connection = True
        try:
            host = self.headers.get("Host")
            require(host in self.server.hosts, "Host not allowed", 403)
            if method == "POST" and self.headers.get("Origin"):
                require(self.headers["Origin"] == "http://" + host, "Origin not allowed", 403)
            url = urlsplit(self.path)
            path = url.path
            if method == "GET" and path in STATIC:
                name, media = STATIC[path]
                return self.reply(200, (ROOT / "static" / name).read_bytes(), media)
            if method == "GET" and path == "/api/config":
                return self.reply(200, {"name": self.server.brand, "title": feature.TITLE,
                                        "subtitle": feature.SUBTITLE, "forms": feature.FORMS,
                                        "publicDashboard": "dashboard" in PUBLIC_GET,
                                        "calendar": "calendar" in PUBLIC_GET,
                                        "wordmark": self.server.wordmark})
            now = int(time.time())
            if method == "GET" and path.startswith("/api/"):
                action = path.removeprefix("/api/")
                if action == "challenge" and action in PUBLIC_GET:
                    self.rate_limit(now)
                if action not in PUBLIC_GET:
                    self.require_admin()
                query = {key: values[0] for key, values in parse_qs(url.query, max_num_fields=12).items()}
                if action == "calendar" and action in PUBLIC_GET:
                    data = self.server.store.run(lambda state: feature.read(state, action, query, now))
                    return self.reply(200, data, "text/calendar; charset=utf-8", "event.ics")
                if action == "report" and "calendar" in PUBLIC_GET:
                    data = self.server.store.run(lambda state: feature.read(state, action, query, now))
                    return self.reply(200, data, "text/csv; charset=utf-8", "registrations.csv")
                result = self.server.store.run(lambda state: feature.read(state, action, query, now))
                return self.reply(200, result)
            if method == "POST" and path == "/api/webhook/github" and hasattr(feature, "webhook"):
                raw = self.read_body()
                secret = self.server.webhook_secret
                require(bool(secret), "Webhook intake disabled", 503)
                signed = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
                supplied = self.headers.get("X-Hub-Signature-256", "")
                require(hmac.compare_digest(signed.encode(), supplied.encode()), "Signature rejected", 401)
                result = self.server.store.run(
                    lambda state: feature.webhook(state, self.headers, self.decode(raw), now), write=True)
                return self.reply(200, result)
            if method == "POST" and path.startswith("/api/actions/"):
                action = path.removeprefix("/api/actions/")
                spec = feature.FORMS.get(action)
                require(spec is not None, "Action unavailable", 404)
                if not spec["public"]:
                    self.require_admin()
                self.rate_limit(now)
                data = self.decode(self.read_body())
                result = self.server.store.run(
                    lambda state: feature.act(state, action, data, now), write=True)
                return self.reply(200, result)
            raise Problem("Page unavailable", 404)
        except Problem as error:
            self.reply(error.status, {"error": str(error)})
        except (ValueError, RecursionError, UnicodeError):
            self.reply(400, {"error": "Invalid request"})
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            return
        except sqlite3.OperationalError:
            self.reply(503, {"error": "Storage temporarily unavailable"})

    def rate_limit(self, now):
        rate = self.server.rate
        rate[:] = [stamp for stamp in rate if stamp > now - 60]
        require(len(rate) < 60, "Try again in one minute", 429)
        rate.append(now)


def make_server(port, db, token, *, synthetic=False):
    server = HTTPServer(("127.0.0.1", port), Handler)
    actual = server.server_port
    server.hosts = {f"127.0.0.1:{actual}", f"localhost:{actual}"}
    server.token = token
    server.store = Store(db, synthetic)
    server.brand = os.environ.get("BOB_BRAND", "B.O.B. — Building on a Budget")
    server.wordmark = "BOB_BRAND" not in os.environ
    server.webhook_secret = os.environ.get("BOB_WEBHOOK_SECRET", "")
    server.rate = []
    return server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--db", default="data/bob.sqlite3")
    parser.add_argument("--demo", action="store_true", help="Seed synthetic data on first launch")
    parser.add_argument("--tick", action="store_true", help="Run one local scheduler pass")
    options = parser.parse_args()
    Path(options.db).parent.mkdir(parents=True, exist_ok=True)
    if options.tick:
        if "tick" not in feature.FORMS or feature.FORMS["tick"]["public"]:
            parser.error("This template has no local scheduler")
        result = Store(options.db, options.demo).run(
            lambda state: feature.act(state, "tick", {}, int(time.time())), write=True)
        print(json.dumps(result))
        return
    token = os.environ.get("BOB_ADMIN_TOKEN")
    if token is not None and (len(token) < 24 or not token.isascii() or not token.isprintable()):
        parser.error("BOB_ADMIN_TOKEN must have at least 24 printable ASCII characters")
    if token is None:
        if not options.demo:
            parser.error("Set BOB_ADMIN_TOKEN or start with --demo")
        token = secrets.token_urlsafe(32)
        print(f"Temporary local operator key: {token}", flush=True)
    with make_server(options.port, options.db, token, synthetic=options.demo) as server:
        print(f"Listening at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
