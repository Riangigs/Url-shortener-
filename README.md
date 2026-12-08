# URL Shortener

A small web service that turns long URLs into short codes and redirects visitors. Built with only the Python standard library.

## What it demonstrates
- Building an HTTP server with `http.server` (routing, status codes, redirects)
- A JSON REST API (`POST /shorten`, `GET /stats/<code>`)
- Persistence with SQLite, collision-safe random code generation (`secrets`)
- Input validation (only `http`/`https` URLs are accepted - blocks `javascript:` links)
- Integration tests that start a real server on a random port

## Requirements
Python 3.8+. No external packages.

## Run it
```bash
python app.py          # http://127.0.0.1:8000
python app.py 5000     # custom port
```
Open the URL in a browser, or use the API:
```bash
curl -X POST http://127.0.0.1:8000/shorten -H "Content-Type: application/json" -d '{"url":"https://github.com"}'
curl -i http://127.0.0.1:8000/<code>
curl http://127.0.0.1:8000/stats/<code>
```

## Run the tests
```bash
python -m unittest discover tests
```

## How it works
`Store` wraps SQLite (`code`, `url`, `hits`). Codes are 6 random letters/digits; if one collides with an existing code the insert fails on the primary key and a new one is tried. Visiting `/<code>` looks the code up, increments `hits`, and replies `302` with a `Location` header.

## Ideas to extend
Custom aliases, link expiry, rate limiting, a Flask/FastAPI rewrite, Docker.
