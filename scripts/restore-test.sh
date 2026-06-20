#!/bin/sh
set -eu

VALIDATE_LIMIT="${VALIDATE_LIMIT:-25}"
KEEP_ENVIRONMENT="${KEEP_ENVIRONMENT:-false}"
COMPOSE_PROJECT_NAME="${COMPOSE_PROJECT_NAME:-atestoaero_restore_test}"

POSTGRES_SNAPSHOT=""
for snapshot in $(ls -1 backups/postgres 2>/dev/null | sort -r); do
  if [ -s "backups/postgres/$snapshot/atestoaero.dump" ]; then
    POSTGRES_SNAPSHOT="$snapshot"
    break
  fi
done

MINIO_SNAPSHOT=""
for snapshot in $(ls -1 backups/minio 2>/dev/null | sort -r); do
  if [ -d "backups/minio/$snapshot/atestoaero" ] && find "backups/minio/$snapshot/atestoaero" -type f | grep -q .; then
    MINIO_SNAPSHOT="$snapshot"
    break
  fi
done

if [ -z "$POSTGRES_SNAPSHOT" ]; then
  echo "Nenhum snapshot PostgreSQL encontrado em backups/postgres."
  exit 1
fi

if [ -z "$MINIO_SNAPSHOT" ]; then
  echo "Nenhum snapshot MinIO encontrado em backups/minio."
  exit 1
fi

export RESTORE_DUMP="/backups/postgres/$POSTGRES_SNAPSHOT/atestoaero.dump"
export RESTORE_SOURCE="/backups/minio/$MINIO_SNAPSHOT/atestoaero"
export RESTORE_VALIDATE_LIMIT="$VALIDATE_LIMIT"

cleanup() {
  if [ "$KEEP_ENVIRONMENT" != "true" ]; then
    docker compose -p "$COMPOSE_PROJECT_NAME" -f docker-compose.restore-test.yml down -v --remove-orphans
  fi
}
trap cleanup EXIT

echo "AtestoAero restore-test"
echo "PostgreSQL snapshot: $POSTGRES_SNAPSHOT"
echo "MinIO snapshot:      $MINIO_SNAPSHOT"
echo

docker compose -p "$COMPOSE_PROJECT_NAME" -f docker-compose.restore-test.yml down -v --remove-orphans
docker compose -p "$COMPOSE_PROJECT_NAME" -f docker-compose.restore-test.yml up -d restore-db restore-minio restore-minio-init
docker compose -p "$COMPOSE_PROJECT_NAME" -f docker-compose.restore-test.yml run --rm restore-postgres
docker compose -p "$COMPOSE_PROJECT_NAME" -f docker-compose.restore-test.yml run --rm restore-minio-data
docker compose -p "$COMPOSE_PROJECT_NAME" -f docker-compose.restore-test.yml run --rm restore-verify

echo
echo "Restore-test concluido com sucesso."
