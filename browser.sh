#!/bin/sh
set -eu
export DATABASE_URL=sqlite:////tmp/lifelink-browser-$$.db
export LIFELINK_KEY=$(openssl rand -hex 32)
.venv/bin/python -m uvicorn backend.main:app --port 8011 >/tmp/llbrowser-api-$$.log 2>&1 &
pid=$!
trap 'kill "$pid"' EXIT
curl --retry 60 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:8011/openapi.json >/dev/null
PYTHONPATH=. .venv/bin/python tests/browser.py
