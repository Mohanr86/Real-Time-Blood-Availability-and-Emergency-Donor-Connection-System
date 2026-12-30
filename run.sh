#!/bin/sh
set -eu
set -a
. ./.env
export DATABASE_URL="postgresql+psycopg://postgres:$POSTGRES_PASSWORD@127.0.0.1:55432/postgres"
exec .venv/bin/python "$@"
