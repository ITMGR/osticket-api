#!/bin/sh
set -eu

cd "$(dirname "$0")"

if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
  COMPOSE="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE="docker-compose"
else
  echo "Docker Compose is required to run tests. No pytest install is needed on the host/OpenClaw container." >&2
  exit 127
fi

$COMPOSE -f docker-compose.test.yml build test
$COMPOSE -f docker-compose.test.yml run --rm test "$@"
