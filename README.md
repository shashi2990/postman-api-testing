# Postman API testing — CRUD demonstration

This collection creates, retrieves, updates and deletes a synthetic person in a disposable local API. Import the collection and Local API environment. The default target is localhost:3000. Use only an isolated authorized API because the requests mutate state.

Run with Newman after installing it in an approved local environment:

    newman run "CI-CD.postman_collection.json" -e "Local API.postman_environment.json"

The tests assert status and response IDs, avoid logging full response bodies, and use generated synthetic names. The collection assumes a JSON CRUD API with server-generated IDs or the supplied numeric ID and a JSON response for POST/GET/PATCH. Adjust the contract for your actual test service. No API server is provided here; CI validates collection structure only. Never commit production environment exports or tokens.

The lifecycle now re-reads the record after PATCH (including a 204 response) and expects 404 or 410 on GET after DELETE. The disposable API must implement those semantics.
