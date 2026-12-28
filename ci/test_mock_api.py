"""Offline HTTP regression tests using an isolated, ephemeral loopback server."""
import http.client
import json
import threading
import unittest
from http.server import HTTPServer

from ci.mock_api import Handler


class MockApiTests(unittest.TestCase):
    def setUp(self):
        handler = type("IsolatedHandler", (Handler,), {"records": {}})
        self.server = HTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01})
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join, 2)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=2)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            raw = response.read()
            return response.status, json.loads(raw) if raw else None
        finally:
            connection.close()

    def post(self, person):
        return self.request("POST", "/persons", json.dumps(person))

    def test_crud_lifecycle(self):
        person = {"id": "42", "firstname": "Example"}
        self.assertEqual(self.post(person), (201, person))
        self.assertEqual(self.request("GET", "/persons/42"), (200, person))
        updated = {"id": "42", "firstname": "Updated"}
        self.assertEqual(self.request("PATCH", "/persons/42", '{"firstname":"Updated"}'), (200, updated))
        self.assertEqual(self.request("GET", "/persons/42"), (200, updated))
        self.assertEqual(self.request("DELETE", "/persons/42")[0], 204)
        self.assertEqual(self.request("GET", "/persons/42")[0], 404)
        self.assertEqual(self.request("DELETE", "/persons/42")[0], 404)

    def test_duplicate_id(self):
        self.assertEqual(self.post({"id": 42})[0], 201)
        self.assertEqual(self.post({"id": "42"})[0], 409)
        self.assertEqual(self.request("GET", "/persons/42"), (200, {"id": 42}))

    def test_invalid_json_and_body_types(self):
        for body in (b"", b"{", b"[]", b"null", b"42", b'"text"', b"\xff", b'{"id":NaN}'):
            with self.subTest(body=body):
                self.assertEqual(self.request("POST", "/persons", body)[0], 400)
        self.assertEqual(self.request("GET", "/health"), (200, {"status": "ok"}))

    def test_missing_or_invalid_ids(self):
        for person in ({}, {"id": None}, {"id": ""}, {"id": " "}, {"id": []}, {"id": True}, {"id": 1.5}):
            with self.subTest(person=person):
                self.assertEqual(self.post(person)[0], 400)

    def test_body_limit(self):
        self.assertEqual(self.request("POST", "/persons", b"x" * (64 * 1024 + 1))[0], 413)
        self.assertEqual(self.request("GET", "/health")[0], 200)

    def test_invalid_content_length(self):
        for value in ("-1", "not-a-number"):
            with self.subTest(value=value):
                self.assertEqual(self.request("POST", "/persons", b"", {"Content-Length": value})[0], 400)

    def test_patch_cannot_modify_identity_or_corrupt_record(self):
        person = {"id": "42", "firstname": "Example"}
        self.assertEqual(self.post(person)[0], 201)
        for body in ('{"id":"99","firstname":"Invalid"}', '{"id":"42"}', '{"firstname":NaN}', '[]', '{'):
            with self.subTest(body=body):
                self.assertEqual(self.request("PATCH", "/persons/42", body)[0], 400)
                self.assertEqual(self.request("GET", "/persons/42"), (200, person))
        self.assertEqual(self.request("GET", "/persons/99")[0], 404)

    def test_unknown_routes_and_records(self):
        self.assertEqual(self.request("POST", "/unknown", "{}")[0], 404)
        self.assertEqual(self.request("PATCH", "/persons/unknown", "{}")[0], 404)
        self.assertEqual(self.request("GET", "/persons/unknown")[0], 404)


if __name__ == "__main__":
    unittest.main()
