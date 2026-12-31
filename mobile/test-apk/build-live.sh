#!/bin/sh
set -eu
: "${LIFELINK_WEB_URL:?A verified deployment URL is required for a live build}"
exec "$(dirname "$0")/build.sh" "$@"
