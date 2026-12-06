"""Smoke-test the server, browser assets, authorization and input guards."""
import json
import os
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import make_server
from common import Problem


class HttpTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        import secrets
        self.key = secrets.token_urlsafe(25)
        self.server = make_server(0, os.path.join(self.directory.name, "test.sqlite3"), self.key, synthetic=True)
        self.addCleanup(self.server.server_close)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.shutdown)
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def fetch(self, path, data=None, extra=None, operator=False):
        headers = {"Content-Type": "application/json"} if data is not None else {}
        if operator:
            headers["Authorization"] = f"Bearer {self.key}"
        headers.update(extra or {})
        request = Request(self.base + path, data=data, headers=headers)
        try:
            with urlopen(request, timeout=5) as response:
                return response.status, response.read(), response.headers
        except HTTPError as error:
            return error.code, error.read(), error.headers

    def test_front_page_and_operator_dashboard(self):
        status, html, headers = self.fetch("/")
        self.assertEqual(status, 200)
        self.assertIn(b'id="dashboard"', html)
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertEqual(self.fetch("/api/dashboard")[0], 401)
        self.assertEqual(self.fetch("/api/dashboard", operator=True)[0], 200)
        config = json.loads(self.fetch("/api/config")[1])
        self.assertTrue(config["forms"])
        self.assertEqual(self.fetch("/static/bob-wordmark.webp")[1][:4], b"RIFF")
        self.assertEqual(self.fetch("/static/app.js")[0], 200)

    def test_request_guards(self):
        self.assertEqual(self.fetch("/api/config", extra={"Host": "other.invalid"})[0], 403)
        config = json.loads(self.fetch("/api/config")[1])
        action = next(name for name, spec in config["forms"].items() if not spec["public"])
        route = f"/api/actions/{action}"
        self.assertEqual(self.fetch(route, b"{}")[0], 401)
        self.assertEqual(self.fetch(route, b"{}", {"Origin": "https://other.invalid"}, True)[0], 403)
        self.assertEqual(self.fetch(route, b"{}", {"Content-Type": "text/plain"}, True)[0], 415)
        self.assertEqual(self.fetch(route, b"[]", operator=True)[0], 400)
        self.assertEqual(self.fetch(route, b"x" * 262145, operator=True)[0], 413)

    def test_failed_write_rolls_back_and_seed_does_not_replace_data(self):
        from app import Store
        path = os.path.join(self.directory.name, "test.sqlite3")
        store = self.server.store
        def failure(state):
            state["test_marker"] = True
            raise Problem("rollback")
        with self.assertRaises(Problem):
            store.run(failure, write=True)
        self.assertFalse(store.run(lambda state: state.get("test_marker")))
        store.run(lambda state: state.update(test_marker=True), write=True)
        self.assertTrue(Store(path, synthetic=True).run(lambda state: state["test_marker"]))
