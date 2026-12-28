"""Disposable synthetic CRUD API for running the Postman collection in CI."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

MAX_BODY_SIZE = 64 * 1024


class RequestError(ValueError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def reject_constant(value):
    raise ValueError("Non-standard JSON constant")


class Handler(BaseHTTPRequestHandler):
    records = {}

    def respond(self, status, data=None):
        self.send_response(status)
        if data is not None:
            body = json.dumps(data).encode()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if data is not None:
            self.wfile.write(body)

    def body(self):
        lengths = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") or len(lengths) != 1:
            raise RequestError(400, "One Content-Length header is required")
        length = lengths[0]
        if not length.isascii() or not length.isdecimal():
            raise RequestError(400, "Invalid Content-Length")
        try:
            length = int(length)
        except ValueError:
            raise RequestError(400, "Invalid Content-Length") from None
        if length == 0:
            raise RequestError(400, "Request body is required")
        if length > MAX_BODY_SIZE:
            raise RequestError(413, "Payload exceeds 64 KiB")
        try:
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError("Incomplete body")
            data = json.loads(raw.decode("utf-8"), parse_constant=reject_constant)
        except (ValueError, UnicodeError, RecursionError, TimeoutError):
            raise RequestError(400, "Invalid JSON") from None
        if not isinstance(data, dict):
            raise RequestError(400, "JSON object is required")
        return data

    def request_error(self, error):
        self.close_connection = True
        self.respond(error.status, {"error": str(error)})

    def do_POST(self):
        if self.path != "/persons":
            return self.respond(404)
        try:
            person = self.body()
            identifier = person.get("id")
            if type(identifier) not in (str, int) or not str(identifier).strip():
                raise RequestError(400, "A non-empty string or integer id is required")
        except RequestError as error:
            return self.request_error(error)
        person_id = str(identifier)
        if person_id in self.records:
            return self.respond(409)
        self.records[person_id] = person
        self.respond(201, person)

    def person_id(self):
        return self.path.removeprefix("/persons/") if self.path.startswith("/persons/") else None

    def do_GET(self):
        if self.path == "/health":
            return self.respond(200, {"status": "ok"})
        person = self.records.get(self.person_id())
        self.respond(200, person) if person is not None else self.respond(404)

    def do_PATCH(self):
        person = self.records.get(self.person_id())
        if person is None:
            return self.respond(404)
        try:
            changes = self.body()
            if "id" in changes:
                raise RequestError(400, "Person id cannot be updated")
        except RequestError as error:
            return self.request_error(error)
        person.update(changes)
        self.respond(200, person)

    def do_DELETE(self):
        if self.records.pop(self.person_id(), None) is None:
            return self.respond(404)
        self.respond(204)

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 3000), Handler).serve_forever()
