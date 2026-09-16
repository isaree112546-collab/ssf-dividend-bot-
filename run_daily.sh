#!/bin/bash
# run_daily.sh
# ==============
# สคริปต์ตัวกลางที่ cron จะเรียกใช้ (cron รันแบบไม่มี environment variables ที่เราตั้งไว้ใน
# Terminal ตอนพิมพ์เอง ต้องโหลดจากไฟล์ .env แทน)
#
# ต้องทำก่อนใช้งาน 1 ครั้ง:
#   1) cp .env.example .env
#   2) แก้ไฟล์ .env ใส่ค่าจริง (SMTP_PASSWORD ฯลฯ)
#   3) chmod +x run_daily.sh
#   4) ทดสอบรันด้วยมือก่อน: ./run_daily.sh

# ไปที่โฟลเดอร์ของโปรเจกต์นี้เสมอ ไม่ว่า cron จะเรียกจากที่ไหน
cd "$(dirname "$0")"

# โหลดค่า SMTP/LINE จากไฟล์ .env (ไฟล์นี้ต้องสร้างเองจาก .env.example ก่อน)
if [ -f .env ]; then
  source .env
else
  echo "ไม่พบไฟล์ .env — กรุณา cp .env.example .env แล้วใส่ค่าจริงก่อนใช้งาน"
  exit 1
fi

TODAY=$(date +%Y-%m-%d)

echo "=== [$TODAY $(date +%H:%M)] เริ่มดึงข่าว Corporate Action ==="
python3 set_ca_dividend_scraper.py --date "$TODAY"

echo "=== ส่งอีเมลสรุปประจำวัน ==="
python3 send_email_alert.py --date "$TODAY"

# ถ้าตั้งค่า LINE ไว้แล้ว ให้เปิดคอมเมนต์บรรทัดล่างนี้ด้วย
# python3 send_line_alert.py --date "$TODAY"

echo "=== เสร็จสิ้น ==="
