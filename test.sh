#!/bin/sh
set -eu
. ./.env
db="lifelink_test_$$"
docker compose exec -T db createdb -U postgres "$db"
trap 'docker compose exec -T db dropdb -U postgres "$db"' EXIT
export TEST_URL="postgresql+psycopg://postgres:$POSTGRES_PASSWORD@127.0.0.1:55432/$db"
.venv/bin/python -m pytest -q -x --tb=short
