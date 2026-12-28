# Postman API testing — CRUD demonstration

This collection creates, retrieves, updates and deletes a synthetic person in a disposable local API. Import the collection and Local API environment. The default target is localhost:3000. Use only an isolated authorized API because the requests mutate state.

Start the disposable loopback server in one terminal:

    python ci/mock_api.py

Run with Newman in a second terminal after installing it in an approved local environment:

    newman run "CI-CD.postman_collection.json" -e "Local API.postman_environment.json"

The tests assert status and response IDs, avoid logging full response bodies, and use generated synthetic names. The collection assumes a JSON CRUD API with server-generated IDs or the supplied numeric ID and a JSON response for POST/GET/PATCH. Adjust the contract for your actual test service. CI validates collection structure, runs offline Python HTTP regression tests, and executes the collection against the disposable API. CI publishes an HTML report and Newman JUnit XML. Never commit production environment exports or tokens.

The lifecycle now re-reads the record after PATCH (including a 204 response) and expects 404 or 410 on GET after DELETE. The disposable API must implement those semantics.

## Mock API regression tests

Run the standard-library tests without Newman, a real backend, or additional dependencies:

    python -m unittest -v ci.test_mock_api

The API returns 400 for malformed JSON, invalid or missing IDs, and attempted ID changes; 409 for duplicate IDs; and 413 for request bodies above 64 KiB. It accepts non-empty string or integer IDs. Rejected PATCH requests leave records unchanged. These checks describe the disposable mock, not a production service contract.
