#!/bin/sh
set -eu
umask 077
mkdir -p backups
target=backups/$(date -u +%Y%m%dT%H%M%S).dump
set -C
docker compose exec -T db pg_dump -U postgres -Fc postgres > "$target"
docker compose exec -T db pg_restore --list < "$target" >/dev/null
echo "$target"
