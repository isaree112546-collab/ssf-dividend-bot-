"""
send_line_alert.py
=====================
ส่งข้อความแจ้งเตือนเข้า LINE ผ่าน Messaging API (push message) — ทั้งแบบทันทีที่เจอ
ข่าวใหม่ (เรียกจาก set_ca_dividend_scraper.py) และแบบสรุปประจำวัน (รันแยกทีหลัง)

ตั้งค่าที่ต้องทำก่อนใช้งาน — ดูขั้นตอนละเอียดใน README.md หัวข้อ
"ตั้งค่า LINE Messaging API" แต่สรุปสั้นๆ คือต้องมี 2 environment variables:

    LINE_CHANNEL_ACCESS_TOKEN   ได้จาก LINE Developers Console (Messaging API channel)
    LINE_USER_ID                userId ของคุณ ได้จากการรัน line_get_user_id.py ครั้งเดียว

วิธีใช้ (สรุปประจำวัน):
    python send_line_alert.py --date 2026-09-08
"""

import argparse
import csv
import os
import requests
from datetime import datetime, timedelta, timezone

OUTPUT_DIR = "output"
TH_TZ = timezone(timedelta(hours=7))
LINE_PUSH_URL = "https://api.line.me/v2/bot/message/push"


def parse_date_flexible(s: str):
    if not s:
        return None
    s = s.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def days_until(d):
    if not d:
        return None
    today = datetime.now(TH_TZ).replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
    return (d.replace(hour=0, minute=0, second=0, microsecond=0) - today).days


def days_label(d):
    if d is None:
        return "-"
    if d == 0:
        return "วันนี้"
    if d > 0:
        return f"อีก {d} วัน"
    return f"ผ่านมาแล้ว {-d} วัน"


def load_rows(csv_path: str) -> list[dict]:
    if not os.path.exists(csv_path):
        return []
    with open(csv_path, encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if r.get("symbol", "").strip()]


def _push(text: str):
    token = os.environ["LINE_CHANNEL_ACCESS_TOKEN"]
    to = os.environ["LINE_USER_ID"]

    # LINE จำกัดข้อความ text แต่ละก้อนไม่เกิน 5000 ตัวอักษร ตัดให้ปลอดภัยไว้ก่อน
    if len(text) > 4900:
        text = text[:4890] + "\n...(ตัดข้อความ ดูฉบับเต็มได้จากอีเมล/dashboard)"

    resp = requests.post(
        LINE_PUSH_URL,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        json={"to": to, "messages": [{"type": "text", "text": text}]},
        timeout=15,
    )
    resp.raise_for_status()
    print("ส่งข้อความเข้า LINE เรียบร้อย")


def build_instant_text(row: dict) -> str:
    xd = parse_date_flexible(row.get("xd_date", ""))
    d = days_until(xd)
    return (
        f"🔔 พบข่าวปันผลใหม่: {row.get('symbol','')}\n"
        f"{row.get('company_name','')}\n"
        "──────────────\n"
        f"ประเภท: {row.get('dividend_type','-')}\n"
        f"จำนวน: {row.get('dividend_amount_baht') or '-'} บาท/หุ้น\n"
        f"ประกาศ: {row.get('announce_date','-')}\n"
        f"XD: {row.get('xd_date','-') or '-'} ({days_label(d)})\n"
        + (f"\n{row['source_url']}" if row.get("source_url") else "")
    )


def send_instant_alert(row: dict):
    """เรียกใช้จาก set_ca_dividend_scraper.py ทันทีที่เจอหุ้น SSF ที่ประกาศปันผล"""
    _push(build_instant_text(row))


def build_summary_text(rows: list[dict], date_str: str) -> str:
    for r in rows:
        r["_xd"] = parse_date_flexible(r.get("xd_date", ""))
        r["_days"] = days_until(r["_xd"])
    rows.sort(key=lambda r: (r["_days"] is None, r["_days"] if r["_days"] is not None else 0))

    urgent = [r for r in rows if r["_days"] is not None and 0 <= r["_days"] <= 3]

    if not rows:
        return f"📋 สรุป {date_str}: ไม่มีหุ้น SSF ประกาศปันผลวันนี้"

    lines = [f"📋 สรุป Corporate Action วันที่ {date_str}", f"ทั้งหมด {len(rows)} รายการ"]
    if urgent:
        lines.append(f"⚠️ {len(urgent)} รายการขึ้น XD ภายใน 3 วัน")
    lines.append("──────────────")

    for r in rows:
        flag = "⚠️ " if (r["_days"] is not None and 0 <= r["_days"] <= 3) else "• "
        lines.append(
            f"{flag}{r.get('symbol','')} | {r.get('dividend_type','-')} "
            f"{r.get('dividend_amount_baht') or '-'} บ. | XD {r.get('xd_date') or '-'} "
            f"({days_label(r['_days'])})"
        )

    return "\n".join(lines)


def send_summary(rows: list[dict], date_str: str):
    _push(build_summary_text(rows, date_str))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=datetime.now(TH_TZ).strftime("%Y-%m-%d"))
    parser.add_argument("--send-empty", action="store_true")
    args = parser.parse_args()

    csv_path = os.path.join(OUTPUT_DIR, f"{args.date}_ca_dividend_ssf.csv")
    rows = load_rows(csv_path)

    if not rows and not args.send_empty:
        print(f"ไม่มีรายการในไฟล์ {csv_path} — ข้ามการส่ง LINE (ใส่ --send-empty ถ้าต้องการส่งทุกวัน)")
        return

    send_summary(rows, args.date)


if __name__ == "__main__":
    main()
