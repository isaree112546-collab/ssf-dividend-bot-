#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"

if [ -f .env ]; then
  set -a
  source .env
  set +a
else
  echo "ไม่พบไฟล์ .env — กรุณา cp .env.example .env แล้วใส่ค่าจริงก่อนใช้งาน" >&2
  exit 1
fi

TODAY=$(date +%Y-%m-%d)

echo "=== [$TODAY $(date +%H:%M)] เริ่มดึงข่าว Corporate Action ==="
python3 -u set_ca_dividend_scraper.py --date "$TODAY"

echo "=== ส่งอีเมลสรุปประจำวัน ==="
python3 -u send_email_alert.py --date "$TODAY"

echo "=== เสร็จสิ้น ==="
