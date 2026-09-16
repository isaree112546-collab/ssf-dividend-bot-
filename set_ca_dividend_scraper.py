"""
set_ca_dividend_scraper.py
============================
สคริปต์หลัก รันทุกวัน (ผ่าน cron / Task Scheduler) เพื่อ:

  1. ดึงข่าว "Corporate Action" (type=4) ของหุ้น (securityType=S) จากบริษัทจดทะเบียน (source=company)
     จากหน้า https://www.set.or.th/th/market/news-and-alert/news ตามช่วงวันที่กำหนด
  2. กรองเฉพาะ symbol ที่อยู่ใน SSF underlying list (ssf_underlyings.txt จาก get_ssf_underlyings.py)
  3. กรองเฉพาะข่าวที่เกี่ยวกับเงินปันผล (ปันผลเงินสด / ปันผลพิเศษ / หุ้นปันผล ฯลฯ)
  4. เข้าไปอ่านรายละเอียดข่าว (หรือไฟล์แนบ) เพื่อดึง วันที่ขึ้น XD และจำนวนเงินปันผล
  5. เซฟผลลัพธ์เป็น CSV

*** สำคัญ — โปรดอ่านก่อนใช้งานจริง ***
เว็บ SET เป็น Next.js/React SPA ข้อมูลข่าวโหลดผ่าน JSON API เบื้องหลัง ไม่ใช่ HTML ตรงๆ
ผมไม่มีสิทธิ์เข้าถึงโดเมน set.or.th จากสภาพแวดล้อมที่รันโค้ดของผมได้ (ติด allowlist เครือข่าย)
จึงไม่สามารถทดสอบยิง request จริงและยืนยัน field names / selector ที่แน่นอนให้ได้

ดังนั้นก่อนใช้งานจริง ให้ทำตามนี้ 1 ครั้ง:
    1) รัน discover_set_news_api.py เพื่อหา JSON API endpoint จริง แล้วนำมาแทนที่
       ฟังก์ชัน fetch_news_via_api() ด้านล่าง (ผมเตรียม TODO ไว้ให้ชัดเจน)
    2) ถ้าไม่พบ JSON API ที่ใช้ได้ ให้ใช้ fallback fetch_news_via_dom() ซึ่ง scrape จาก DOM
       ที่ render แล้ว โดยต้องเปิด Chrome DevTools ดู CSS selector ของการ์ดข่าวแต่ละอัน
       แล้วแก้ selector ใน TODO ให้ตรงกับของจริง
"""

import argparse
import csv
import os
import re
from datetime import datetime, timedelta, timezone

from playwright.sync_api import sync_playwright

try:
    from send_email_alert import send_instant_alert as send_email_instant_alert
except Exception:
    send_email_instant_alert = None

try:
    from send_line_alert import send_instant_alert as send_line_instant_alert
except Exception:
    send_line_instant_alert = None

BASE_NEWS_URL = "https://www.set.or.th/th/market/news-and-alert/news"
SSF_FILE = "ssf_underlyings.txt"
OUTPUT_DIR = "output"

# คำที่บ่งชี้ว่าเป็นข่าวเกี่ยวกับเงินปันผล (ปรับ/เพิ่มคำได้ตามจริง)
DIVIDEND_KEYWORDS = [
    "เงินปันผล",
    "ปันผลพิเศษ",
    "จ่ายปันผล",
    "หุ้นปันผล",
    "อัตราเงินปันผล",
]

TH_TZ = timezone(timedelta(hours=7))


# ---------------------------------------------------------------------------
# 1) โหลดรายชื่อหุ้นที่มี Single Stock Futures
# ---------------------------------------------------------------------------
def load_ssf_symbols(path: str = SSF_FILE) -> set[str]:
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"ไม่พบไฟล์ {path} — กรุณารัน get_ssf_underlyings.py ก่อน"
        )
    with open(path, encoding="utf-8") as f:
        return {line.strip().upper() for line in f if line.strip()}


# ---------------------------------------------------------------------------
# 2) ดึงรายการข่าว Corporate Action ของวันที่กำหนด
# ---------------------------------------------------------------------------
def fetch_news_via_api(date_str: str, page) -> list[dict] | None:
    """
    TODO: หลังรัน discover_set_news_api.py แล้วเจอ endpoint จริง (เช่น
    https://www.set.or.th/api/set/news/search?...) ให้แก้ฟังก์ชันนี้เป็นการเรียก
    endpoint นั้นตรงๆ ด้วย requests (เร็วกว่า ไม่ต้องเปิด browser) แล้ว return
    list ของ dict เช่น
        [{"symbol": "PTT", "companyName": "...", "subject": "...",
          "publishDate": "2026-09-08", "detailUrl": "https://..."}, ...]
    ถ้ายังไม่ทราบ endpoint ให้ฟังก์ชันนี้ return None เพื่อ fallback ไปใช้ DOM scraping
    """
    captured_payload = {}

    def on_response(response):
        try:
            if "application/json" not in response.headers.get("content-type", ""):
                return
            url = response.url
            # TODO: แก้ keyword ให้ตรงกับ endpoint จริงที่เจอจาก discover_set_news_api.py
            if "news" in url and ("search" in url or "type=4" in url or "type" in url):
                data = response.json()
                captured_payload["data"] = data
        except Exception:
            pass

    page.on("response", on_response)
    url = f"{BASE_NEWS_URL}?source=company&securityType=S&type=4&fromDate={date_str}&toDate={date_str}"
    page.goto(url, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(3000)

    if "data" not in captured_payload:
        return None

    raw = captured_payload["data"]
    # โครงสร้าง JSON จริงอาจเป็น {"newsList":[...]}, {"items":[...]}, หรือ list ตรงๆ
    # TODO: ปรับตาม field จริงหลัง inspect ไฟล์ที่ discover_set_news_api.py เซฟไว้
    items = raw if isinstance(raw, list) else raw.get("newsList") or raw.get("items") or []

    results = []
    for it in items:
        results.append(
            {
                "symbol": (it.get("symbol") or it.get("securitySymbol") or "").upper(),
                "company_name": it.get("companyName") or it.get("nameTH") or "",
                "subject": it.get("subject") or it.get("title") or it.get("newsSubject") or "",
                "publish_date": it.get("publishDate") or it.get("newsDate") or date_str,
                "detail_url": it.get("detailUrl") or it.get("url") or "",
            }
        )
    return results


def fetch_news_via_dom(date_str: str, page) -> list[dict]:
    """
    Fallback: scrape จาก DOM ที่ render เสร็จแล้ว (ใช้ตอนหา JSON API ไม่เจอ)
    TODO: selector ด้านล่างเป็นตัวอย่าง โปรดเปิด DevTools บนหน้าเว็บจริงแล้วแก้ให้ตรง
    """
    url = f"{BASE_NEWS_URL}?source=company&securityType=S&type=4&fromDate={date_str}&toDate={date_str}"
    page.goto(url, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(3000)

    # TODO: ปรับ selector ให้ตรงกับการ์ดข่าวจริงบนหน้าเว็บ
    cards = page.query_selector_all("[class*='news-item'], [class*='NewsItem'], li article")

    results = []
    for card in cards:
        text = card.inner_text()
        link_el = card.query_selector("a")
        href = link_el.get_attribute("href") if link_el else ""
        # พยายามแยก symbol ออกจากข้อความ (มักอยู่บรรทัดแรกเป็นตัวพิมพ์ใหญ่)
        m = re.search(r"\b[A-Z]{2,10}\b", text)
        symbol = m.group(0) if m else ""
        results.append(
            {
                "symbol": symbol,
                "company_name": "",
                "subject": text.replace("\n", " ").strip(),
                "publish_date": date_str,
                "detail_url": href if href.startswith("http") else f"https://www.set.or.th{href}",
            }
        )
    return results


# ---------------------------------------------------------------------------
# 3) กรองเฉพาะหุ้นที่มี SSF + เป็นข่าวปันผล
# ---------------------------------------------------------------------------
def filter_ssf_dividend_news(news_items: list[dict], ssf_symbols: set[str]) -> list[dict]:
    filtered = []
    for item in news_items:
        symbol = item.get("symbol", "").upper()
        subject = item.get("subject", "")
        if symbol in ssf_symbols and any(k in subject for k in DIVIDEND_KEYWORDS):
            filtered.append(item)
    return filtered


# ---------------------------------------------------------------------------
# 4) เข้าไปดึงรายละเอียด: วันที่ขึ้น XD, จำนวนเงินปันผล, ประเภทปันผล
# ---------------------------------------------------------------------------
XD_PATTERNS = [
    r"วันที่ไม่ได้รับสิทธิ(?:ปันผล)?\s*\(?XD\)?\s*[:：]?\s*([0-9]{1,2}[/\-][0-9]{1,2}[/\-][0-9]{2,4})",
    r"XD\s*[:：]?\s*([0-9]{1,2}[/\-][0-9]{1,2}[/\-][0-9]{2,4})",
]

DIVIDEND_AMOUNT_PATTERNS = [
    r"อัตราเงินปันผล(?:จ่าย)?\s*[:：]?\s*([0-9]+(?:\.[0-9]+)?)\s*บาท",
    r"เงินปันผล(?:จ่าย)?\s*[:：]?\s*([0-9]+(?:\.[0-9]+)?)\s*บาท(?:ต่อหุ้น)?",
]


def extract_detail_info(text: str) -> dict:
    xd_date = ""
    for pat in XD_PATTERNS:
        m = re.search(pat, text)
        if m:
            xd_date = m.group(1)
            break

    dividend_amount = ""
    for pat in DIVIDEND_AMOUNT_PATTERNS:
        m = re.search(pat, text)
        if m:
            dividend_amount = m.group(1)
            break

    if "ปันผลพิเศษ" in text:
        dividend_type = "เงินปันผลพิเศษ"
    elif "หุ้นปันผล" in text:
        dividend_type = "หุ้นปันผล"
    elif "เงินปันผล" in text:
        dividend_type = "เงินปันผลปกติ"
    else:
        dividend_type = "ไม่ทราบ/โปรดตรวจสอบ"

    return {"xd_date": xd_date, "dividend_amount": dividend_amount, "dividend_type": dividend_type}


def fetch_detail_text(url: str, page) -> str:
    if not url:
        return ""
    try:
        page.goto(url, wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(1500)
        return page.inner_text("body")
    except Exception as e:
        print(f"  [warn] เปิดรายละเอียดไม่ได้ {url}: {e}")
        return ""


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def run(date_str: str):
    ssf_symbols = load_ssf_symbols()
    print(f"โหลด SSF underlying symbols: {len(ssf_symbols)} ตัว")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        news_items = fetch_news_via_api(date_str, page)
        if news_items is None:
            print("ไม่พบ JSON API ที่ใช้งานได้ -> fallback ไปใช้ DOM scraping")
            news_items = fetch_news_via_dom(date_str, page)

        print(f"ข่าว Corporate Action ทั้งหมดวันที่ {date_str}: {len(news_items)} รายการ")

        matched = filter_ssf_dividend_news(news_items, ssf_symbols)
        print(f"ตรงเงื่อนไข (มี SSF + เป็นข่าวปันผล): {len(matched)} รายการ")

        rows = []
        for item in matched:
            detail_text = fetch_detail_text(item.get("detail_url", ""), page)
            info = extract_detail_info(detail_text or item.get("subject", ""))
            row = {
                "symbol": item.get("symbol", ""),
                "company_name": item.get("company_name", ""),
                "announce_date": item.get("publish_date", date_str),
                "xd_date": info["xd_date"],
                "dividend_type": info["dividend_type"],
                "dividend_amount_baht": info["dividend_amount"],
                "subject": item.get("subject", ""),
                "source_url": item.get("detail_url", ""),
            }
            rows.append(row)

            # ส่งแจ้งเตือนทันทีที่เจอ (ทีละตัว) — ผ่านทั้งอีเมลและ LINE ถ้าตั้งค่าไว้
            if send_email_instant_alert is not None:
                try:
                    send_email_instant_alert(row)
                    print(f"  [email] ส่งแจ้งเตือนทันทีสำหรับ {row['symbol']} แล้ว")
                except KeyError:
                    print("  [email] ข้าม — ยังไม่ได้ตั้งค่า environment variables SMTP_HOST/SMTP_USER/SMTP_PASSWORD")
                except Exception as e:
                    print(f"  [email] ส่งไม่สำเร็จสำหรับ {row['symbol']}: {e}")

            if send_line_instant_alert is not None:
                try:
                    send_line_instant_alert(row)
                    print(f"  [line] ส่งแจ้งเตือนทันทีสำหรับ {row['symbol']} แล้ว")
                except KeyError:
                    print("  [line] ข้าม — ยังไม่ได้ตั้งค่า environment variables LINE_CHANNEL_ACCESS_TOKEN/LINE_USER_ID")
                except Exception as e:
                    print(f"  [line] ส่งไม่สำเร็จสำหรับ {row['symbol']}: {e}")

        browser.close()

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_path = os.path.join(OUTPUT_DIR, f"{date_str}_ca_dividend_ssf.csv")
    latest_path = os.path.join(OUTPUT_DIR, "latest.csv")
    fieldnames = [
        "symbol",
        "company_name",
        "announce_date",
        "xd_date",
        "dividend_type",
        "dividend_amount_baht",
        "subject",
        "source_url",
    ]
    for path in (out_path, latest_path):
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    print(f"บันทึกผลลัพธ์ {len(rows)} แถว ที่ {out_path}")
    print(f"อัปเดต {latest_path} ให้ dashboard โหลดอัตโนมัติแล้ว")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--date",
        default=datetime.now(TH_TZ).strftime("%Y-%m-%d"),
        help="วันที่ต้องการดึงข่าว (YYYY-MM-DD) ค่าเริ่มต้น = วันนี้ (เวลาไทย)",
    )
    args = parser.parse_args()
    run(args.date)
