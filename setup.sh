#!/bin/sh
# Creates .env with random passwords. Run once.
set -eu
cd "$(dirname "$0")"
[ ! -e .env ] || { echo ".env มีอยู่แล้ว ไม่แก้ไข"; exit 0; }
umask 077
random() { od -An -N24 -tx1 /dev/urandom | tr -d ' \n'; }
cat > .env <<EOF
ADMIN_PASSWORD=$(random)
INFLUX_TOKEN=$(random)
READER_PASSWORD=$(random)
WRITER_PASSWORD=$(random)
HISTORY_DAYS=7
GRAFANA_PORT=3000

# แจ้งเตือนเข้า LINE (ไม่บังคับ) ใช้กับ docker compose --profile line up -d
AUTH_TOKEN=$(random)
LINE_CHANNEL_ACCESS_TOKEN=
LINE_TO=
EOF
echo "สร้าง .env แล้ว รหัสผ่าน Grafana ของผู้ใช้ admin อยู่ในนั้น"
