"""
send_email_alert.py
=====================
อ่านไฟล์ CSV ที่ set_ca_dividend_scraper.py สร้างไว้ในแต่ละวัน แล้วส่งเป็นอีเมลสรุป
(HTML) ให้อัตโนมัติ เรียงตามวันที่ใกล้ขึ้น XD ก่อน พร้อมไฮไลต์ตัวที่ขึ้น XD ภายใน 3 วัน

วิธีใช้:
    python send_email_alert.py --date 2026-09-08
    (ถ้าไม่ใส่ --date จะใช้ไฟล์ของ "วันนี้" อัตโนมัติ)

ตั้งค่าที่ต้องทำก่อนใช้งาน (1 ครั้ง):
  ตั้งค่า environment variables 5 ตัวนี้ (ห้าม hardcode รหัสผ่านในไฟล์โค้ดเด็ดขาด)
    SMTP_HOST      เช่น smtp.gmail.com
    SMTP_PORT      เช่น 587
    SMTP_USER      อีเมลผู้ส่ง เช่น yourname@gmail.com
    SMTP_PASSWORD  App Password (ไม่ใช่รหัสผ่าน Gmail ปกติ — ดูวิธีสร้างใน README.md)
    ALERT_TO       อีเมลผู้รับ (ใส่ได้หลายคน คั่นด้วย , )

  ตัวอย่างการตั้งค่าบน Linux/Mac (ใส่ใน ~/.bashrc หรือไฟล์ .env ที่ไม่ commit ขึ้น git):
    export SMTP_HOST=smtp.gmail.com
    export SMTP_PORT=587
    export SMTP_USER=yourname@gmail.com
    export SMTP_PASSWORD=xxxx xxxx xxxx xxxx
    export ALERT_TO=me@example.com,team@example.com
"""

import argparse
import csv
import os
import smtplib
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

OUTPUT_DIR = "output"
TH_TZ = timezone(timedelta(hours=7))

# อีเมลผู้รับเริ่มต้น (ใช้เมื่อไม่ได้ตั้งค่า environment variable ALERT_TO)
# แก้ตรงนี้ได้เลยถ้าต้องการเปลี่ยนผู้รับ หรือจะ override ด้วย env var ALERT_TO ก็ได้
DEFAULT_ALERT_TO = "isaree112546@gmail.com"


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


def load_rows(csv_path: str) -> list[dict]:
    if not os.path.exists(csv_path):
        return []
    with open(csv_path, encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if r.get("symbol", "").strip()]


def build_html(rows: list[dict], date_str: str) -> str:
    for r in rows:
        r["_xd"] = parse_date_flexible(r.get("xd_date", ""))
        r["_days"] = days_until(r["_xd"])

    rows.sort(key=lambda r: (r["_days"] is None, r["_days"] if r["_days"] is not None else 0))

    urgent = [r for r in rows if r["_days"] is not None and 0 <= r["_days"] <= 3]

    def row_html(r):
        is_urgent = r["_days"] is not None and 0 <= r["_days"] <= 3
        bg = "#FDECEA" if is_urgent else "#FFFFFF"
        days_label = (
            "-" if r["_days"] is None
            else "วันนี้" if r["_days"] == 0
            else f"อีก {r['_days']} วัน" if r["_days"] > 0
            else f"ผ่านมาแล้ว {-r['_days']} วัน"
        )
        return f"""
        <tr style="background:{bg};">
          <td style="padding:10px 12px;font-weight:600;border-bottom:1px solid #EEE;">{r.get('symbol','')}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #EEE;color:#555;">{r.get('company_name','')}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #EEE;">{r.get('dividend_type','')}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #EEE;">{r.get('dividend_amount_baht') or '-'} บาท/หุ้น</td>
          <td style="padding:10px 12px;border-bottom:1px solid #EEE;">{r.get('xd_date') or '-'}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #EEE;font-weight:{'700' if is_urgent else '400'};color:{'#C0392B' if is_urgent else '#333'};">{days_label}</td>
        </tr>"""

    rows_html = "".join(row_html(r) for r in rows) or (
        '<tr><td colspan="6" style="padding:20px;text-align:center;color:#999;">'
        "ไม่มีหุ้นที่เข้าเงื่อนไข (มี SSF + ประกาศปันผล) ในวันนี้</td></tr>"
    )

    return f"""
    <div style="font-family:Arial,Helvetica,sans-serif;max-width:720px;margin:auto;">
      <h2 style="margin-bottom:4px;">สรุป Corporate Action (ปันผล) หุ้นที่มี SSF</h2>
      <p style="color:#666;margin-top:0;">วันที่ข่าว {date_str} &middot; ทั้งหมด {len(rows)} รายการ
        {"&middot; <b style='color:#C0392B;'>" + str(len(urgent)) + " รายการขึ้น XD ภายใน 3 วัน</b>" if urgent else ""}
      </p>
      <table style="width:100%;border-collapse:collapse;font-size:14px;">
        <thead>
          <tr style="background:#1B2635;color:#fff;">
            <th style="padding:10px 12px;text-align:left;">หุ้น</th>
            <th style="padding:10px 12px;text-align:left;">บริษัท</th>
            <th style="padding:10px 12px;text-align:left;">ประเภทปันผล</th>
            <th style="padding:10px 12px;text-align:left;">จำนวน</th>
            <th style="padding:10px 12px;text-align:left;">วันขึ้น XD</th>
            <th style="padding:10px 12px;text-align:left;">นับถอยหลัง</th>
          </tr>
        </thead>
        <tbody>{rows_html}</tbody>
      </table>
      <p style="color:#999;font-size:12px;margin-top:20px;">
        อีเมลนี้ส่งอัตโนมัติจาก set_ca_dividend_scraper.py + send_email_alert.py
      </p>
    </div>
    """


def send_email(html_body: str, subject: str):
    host = os.environ["SMTP_HOST"]
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ["SMTP_USER"]
    password = os.environ["SMTP_PASSWORD"]
    to_addrs = [a.strip() for a in os.environ.get("ALERT_TO", DEFAULT_ALERT_TO).split(",") if a.strip()]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = ", ".join(to_addrs)
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP(host, port) as server:
        server.starttls()
        server.login(user, password)
        server.sendmail(user, to_addrs, msg.as_string())

    print(f"ส่งอีเมลไปที่ {to_addrs} เรียบร้อย")


def build_instant_html(row: dict) -> str:
    """สร้าง HTML สำหรับอีเมลแจ้งเตือนทันที (ทีละ 1 ตัว) ตอนที่สคริปต์เจอข่าวใหม่"""
    xd = parse_date_flexible(row.get("xd_date", ""))
    d = days_until(xd)
    days_label = (
        "-" if d is None
        else "วันนี้" if d == 0
        else f"อีก {d} วัน" if d > 0
        else f"ผ่านมาแล้ว {-d} วัน"
    )
    return f"""
    <div style="font-family:Arial,Helvetica,sans-serif;max-width:600px;margin:auto;">
      <h2 style="margin-bottom:4px;">🔔 พบข่าวปันผลใหม่ — {row.get('symbol','')}</h2>
      <p style="color:#666;margin-top:0;">{row.get('company_name','')}</p>
      <table style="width:100%;border-collapse:collapse;font-size:14px;margin-top:12px;">
        <tr><td style="padding:8px 0;color:#888;width:160px;">ประเภทปันผล</td><td style="padding:8px 0;font-weight:600;">{row.get('dividend_type','') or '-'}</td></tr>
        <tr><td style="padding:8px 0;color:#888;">จำนวนเงินปันผล</td><td style="padding:8px 0;font-weight:600;">{row.get('dividend_amount_baht') or '-'} บาท/หุ้น</td></tr>
        <tr><td style="padding:8px 0;color:#888;">วันที่ประกาศ</td><td style="padding:8px 0;">{row.get('announce_date','') or '-'}</td></tr>
        <tr><td style="padding:8px 0;color:#888;">วันขึ้น XD</td><td style="padding:8px 0;font-weight:600;color:#C0392B;">{row.get('xd_date','') or '-'} ({days_label})</td></tr>
      </table>
      <p style="margin-top:16px;font-size:13.5px;color:#555;">{row.get('subject','')}</p>
      {f'<p><a href="{row["source_url"]}" style="color:#1a73e8;">อ่านข่าวต้นฉบับ →</a></p>' if row.get('source_url') else ''}
      <p style="color:#999;font-size:12px;margin-top:20px;">แจ้งเตือนอัตโนมัติทันทีที่พบข่าว จาก set_ca_dividend_scraper.py</p>
    </div>
    """


def send_instant_alert(row: dict):
    """เรียกใช้จาก set_ca_dividend_scraper.py ทันทีที่เจอหุ้น SSF ที่ประกาศปันผล"""
    subject = f"🔔 [XD Watch] {row.get('symbol','')} ประกาศ{row.get('dividend_type','ปันผล')}"
    html = build_instant_html(row)
    send_email(html, subject)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=datetime.now(TH_TZ).strftime("%Y-%m-%d"))
    parser.add_argument(
        "--send-empty",
        action="store_true",
        help="ส่งอีเมลแม้ไม่มีรายการเข้าเงื่อนไข (ค่าเริ่มต้นจะข้ามการส่งถ้าไม่มีข้อมูล)",
    )
    args = parser.parse_args()

    csv_path = os.path.join(OUTPUT_DIR, f"{args.date}_ca_dividend_ssf.csv")
    rows = load_rows(csv_path)

    if not rows and not args.send_empty:
        print(f"ไม่มีรายการในไฟล์ {csv_path} — ข้ามการส่งอีเมล (ใส่ --send-empty ถ้าต้องการส่งทุกวัน)")
        return

    urgent_count = sum(
        1 for r in rows
        if (d := days_until(parse_date_flexible(r.get("xd_date", "")))) is not None and 0 <= d <= 3
    )
    subject = f"[XD Watch] {args.date} — {len(rows)} หุ้น SSF ประกาศปันผล"
    if urgent_count:
        subject += f" ⚠️ {urgent_count} ตัวใกล้ขึ้น XD"

    html_body = build_html(rows, args.date)
    send_email(html_body, subject)


if __name__ == "__main__":
    main()
