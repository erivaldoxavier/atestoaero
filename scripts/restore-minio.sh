#!/bin/sh
set -eu

MINIO_ENDPOINT="${MINIO_ENDPOINT:-http://minio:9000}"
MINIO_ROOT_USER="${MINIO_ROOT_USER:-minioadmin}"
MINIO_ROOT_PASSWORD="${MINIO_ROOT_PASSWORD:-minioadmin}"
MINIO_BUCKET="${MINIO_BUCKET:-atestoaero}"

if [ -z "${RESTORE_SOURCE:-}" ]; then
  echo "Set RESTORE_SOURCE=/backups/minio/<timestamp>/<bucket>"
  exit 1
fi

if [ ! -d "$RESTORE_SOURCE" ]; then
  echo "Backup folder not found: $RESTORE_SOURCE"
  exit 1
fi

mc alias set local "$MINIO_ENDPOINT" "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD"
mc mb --ignore-existing "local/$MINIO_BUCKET"
mc version enable "local/$MINIO_BUCKET"
mc mirror --preserve --overwrite --remove "$RESTORE_SOURCE" "local/$MINIO_BUCKET"

echo "MinIO restore completed from: $RESTORE_SOURCE"
