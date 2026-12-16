import json
from pathlib import Path

collection = json.loads(Path("CI-CD.postman_collection.json").read_text())
environment = json.loads(Path("Local API.postman_environment.json").read_text())
assert [item["request"]["method"] for item in collection["item"]] == ["POST", "GET", "PATCH", "GET", "DELETE", "GET"]
assert all(item["event"] for item in collection["item"])
assert next(v["value"] for v in environment["values"] if v["key"] == "baseUrl") == "localhost:3000"
print("Collection structure and local default validated; no API requests sent.")

assert collection["item"][3]["name"] == "VerifyPersistedUpdate"
assert collection["item"][5]["name"] == "VerifyDeletedPerson"
