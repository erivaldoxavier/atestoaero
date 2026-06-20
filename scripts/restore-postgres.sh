#!/bin/sh
set -eu

POSTGRES_HOST="${POSTGRES_HOST:-db}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"
POSTGRES_DB="${POSTGRES_DB:-atestoaero}"
POSTGRES_USER="${POSTGRES_USER:-atestoaero}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-atestoaero}"

if [ -z "${RESTORE_DUMP:-}" ]; then
  echo "Set RESTORE_DUMP=/backups/postgres/<timestamp>/atestoaero.dump"
  exit 1
fi

if [ ! -f "$RESTORE_DUMP" ]; then
  echo "Dump not found: $RESTORE_DUMP"
  exit 1
fi

export PGPASSWORD="$POSTGRES_PASSWORD"

pg_restore \
  --host="$POSTGRES_HOST" \
  --port="$POSTGRES_PORT" \
  --username="$POSTGRES_USER" \
  --dbname="$POSTGRES_DB" \
  --clean \
  --if-exists \
  --no-owner \
  --no-acl \
  "$RESTORE_DUMP"

echo "PostgreSQL restore completed from: $RESTORE_DUMP"
