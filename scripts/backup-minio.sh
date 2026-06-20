#!/bin/sh
set -eu

BACKUP_ROOT="${BACKUP_ROOT:-/backups}"
BACKUP_INTERVAL_SECONDS="${BACKUP_INTERVAL_SECONDS:-86400}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
BACKUP_RETENTION_COUNT="${BACKUP_RETENTION_COUNT:-14}"
MINIO_ENDPOINT="${MINIO_ENDPOINT:-http://minio:9000}"
MINIO_ROOT_USER="${MINIO_ROOT_USER:-minioadmin}"
MINIO_ROOT_PASSWORD="${MINIO_ROOT_PASSWORD:-minioadmin}"
MINIO_BUCKET="${MINIO_BUCKET:-atestoaero}"

backup_once() {
  timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
  target_dir="$BACKUP_ROOT/minio/$timestamp"
  bucket_dir="$target_dir/$MINIO_BUCKET"
  manifest_file="$target_dir/manifest.txt"
  versions_file="$target_dir/${MINIO_BUCKET}-versions.jsonl"
  objects_file="$target_dir/${MINIO_BUCKET}-objects.txt"

  mkdir -p "$bucket_dir"
  mc alias set local "$MINIO_ENDPOINT" "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD"

  mc mirror --preserve --overwrite "local/$MINIO_BUCKET" "$bucket_dir"
  mc ls --json --versions --recursive "local/$MINIO_BUCKET" > "$versions_file"
  mc ls --recursive "local/$MINIO_BUCKET" > "$objects_file"

  {
    echo "component=minio"
    echo "created_at_utc=$timestamp"
    echo "endpoint=$MINIO_ENDPOINT"
    echo "bucket=$MINIO_BUCKET"
    echo "mode=mirror_current_objects_with_version_manifest"
    echo "versions_file=$(basename "$versions_file")"
    echo "objects_file=$(basename "$objects_file")"
  } > "$manifest_file"

  snapshot_count="$(ls -1 "$BACKUP_ROOT/minio" 2>/dev/null | wc -l | tr -d ' ')"
  if [ "$snapshot_count" -gt "$BACKUP_RETENTION_COUNT" ]; then
    remove_count="$((snapshot_count - BACKUP_RETENTION_COUNT))"
    for old_snapshot in $(ls -1 "$BACKUP_ROOT/minio" | sort | head -n "$remove_count"); do
      rm -rf "$BACKUP_ROOT/minio/$old_snapshot"
    done
  fi

  echo "MinIO backup completed: $bucket_dir"
}

if [ "${BACKUP_RUN_ONCE:-false}" = "true" ]; then
  backup_once
  exit 0
fi

while true; do
  backup_once
  sleep "$BACKUP_INTERVAL_SECONDS"
done
