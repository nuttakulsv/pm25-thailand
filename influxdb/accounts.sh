#!/bin/bash
# Runs once, when the database is created. Nothing but this container ever holds the admin token.
# Anyone who can open the dashboard can send queries as the "grafana" account, so it may only read.
set -euo pipefail
influx v1 auth create --org pm25 --username grafana --password "$READER_PASSWORD" --read-bucket "$DOCKER_INFLUXDB_INIT_BUCKET_ID" >/dev/null
influx v1 auth create --org pm25 --username writer --password "$WRITER_PASSWORD" --write-bucket "$DOCKER_INFLUXDB_INIT_BUCKET_ID" >/dev/null
echo "created the accounts grafana (read) and writer (write)"
