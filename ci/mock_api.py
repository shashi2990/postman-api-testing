"""Disposable synthetic CRUD API for running the Postman collection in CI."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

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
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))

    def do_POST(self):
        if self.path != "/persons":
            return self.respond(404)
        person = self.body()
        person_id = str(person["id"])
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
        person.update(self.body())
        self.respond(200, person)

    def do_DELETE(self):
        if self.records.pop(self.person_id(), None) is None:
            return self.respond(404)
        self.respond(204)

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 3000), Handler).serve_forever()
