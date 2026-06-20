#!/bin/sh
set -eu

BACKUP_ROOT="${BACKUP_ROOT:-/backups}"
BACKUP_INTERVAL_SECONDS="${BACKUP_INTERVAL_SECONDS:-86400}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
POSTGRES_HOST="${POSTGRES_HOST:-db}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"
POSTGRES_DB="${POSTGRES_DB:-atestoaero}"
POSTGRES_USER="${POSTGRES_USER:-atestoaero}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-atestoaero}"

backup_once() {
  timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
  target_dir="$BACKUP_ROOT/postgres/$timestamp"
  dump_file="$target_dir/${POSTGRES_DB}.dump"
  tmp_dump_file="$dump_file.tmp"
  manifest_file="$target_dir/manifest.txt"

  mkdir -p "$target_dir"
  export PGPASSWORD="$POSTGRES_PASSWORD"

  if ! pg_dump \
      --host="$POSTGRES_HOST" \
      --port="$POSTGRES_PORT" \
      --username="$POSTGRES_USER" \
      --dbname="$POSTGRES_DB" \
      --format=custom \
      --no-owner \
      --no-acl \
      --file="$tmp_dump_file"; then
    rm -f "$tmp_dump_file"
    rmdir "$target_dir" 2>/dev/null || true
    echo "PostgreSQL backup failed; empty dump discarded."
    exit 1
  fi

  mv "$tmp_dump_file" "$dump_file"

  sha256sum "$dump_file" > "$dump_file.sha256"
  {
    echo "component=postgres"
    echo "created_at_utc=$timestamp"
    echo "host=$POSTGRES_HOST"
    echo "database=$POSTGRES_DB"
    echo "user=$POSTGRES_USER"
    echo "format=pg_dump_custom"
    echo "sha256_file=$(basename "$dump_file").sha256"
  } > "$manifest_file"

  find "$BACKUP_ROOT/postgres" -mindepth 1 -maxdepth 1 -type d -mtime +"$BACKUP_RETENTION_DAYS" -exec rm -rf {} +
  echo "PostgreSQL backup completed: $dump_file"
}

if [ "${BACKUP_RUN_ONCE:-false}" = "true" ]; then
  backup_once
  exit 0
fi

while true; do
  backup_once
  sleep "$BACKUP_INTERVAL_SECONDS"
done
