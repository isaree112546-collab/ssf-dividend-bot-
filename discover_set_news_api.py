"""
discover_set_news_api.py
=========================
รันสคริปต์นี้ "ครั้งเดียว" (หรือเวลาที่สคริปต์หลักเริ่มพังเพราะเว็บ SET เปลี่ยนโครงสร้าง)
เพื่อ "ดัก" ดูว่า หน้าเว็บ
    https://www.set.or.th/th/market/news-and-alert/news?source=company&securityType=S&type=4&fromDate=...&toDate=...
เรียก JSON API endpoint ตัวไหนอยู่เบื้องหลัง (เพราะหน้านี้เป็น Next.js/React SPA
ข้อมูลข่าวไม่ได้อยู่ใน HTML ตรงๆ แต่โหลดผ่าน fetch/XHR อีกที)

วิธีใช้:
    pip install -r requirements.txt
    playwright install chromium
    python discover_set_news_api.py

ผลลัพธ์: จะ print URL ของทุก request ที่ตอบกลับเป็น JSON ออกมา พร้อม preview เนื้อหา
และเซฟ response แต่ละตัวไว้ในโฟลเดอร์ ./discovered/  ให้เปิดดูว่าอันไหนคือ "ข่าว"
แล้วนำ URL/parameter pattern นั้นไปใส่ในตัวแปร NEWS_API_URL ที่ไฟล์
set_ca_dividend_scraper.py
"""

import json
import os
from playwright.sync_api import sync_playwright

TARGET_URL = (
    "https://www.set.or.th/th/market/news-and-alert/news"
    "?source=company&securityType=S&type=4"
    "&fromDate=2026-09-08&toDate=2026-09-08"
)

OUT_DIR = "discovered"
os.makedirs(OUT_DIR, exist_ok=True)


def main():
    captured = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        def on_response(response):
            try:
                ctype = response.headers.get("content-type", "")
                if "application/json" in ctype and response.request.method == "GET":
                    url = response.url
                    print(f"[JSON] {response.status}  {url}")
                    captured.append(url)
                    try:
                        body = response.json()
                    except Exception:
                        return
                    fname = os.path.join(
                        OUT_DIR, f"{len(captured):02d}_" + url.split("/")[-1].split("?")[0] + ".json"
                    )
                    with open(fname, "w", encoding="utf-8") as f:
                        json.dump(body, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print("  (skip) ", e)

        page.on("response", on_response)

        print(f"Opening {TARGET_URL}")
        page.goto(TARGET_URL, wait_until="networkidle", timeout=60000)
        # ให้เวลา SPA โหลดข้อมูลเพิ่มเติม (บาง endpoint ยิงหลัง networkidle)
        page.wait_for_timeout(4000)

        browser.close()

    print("\n=== สรุป JSON endpoints ที่เจอ ===")
    for u in captured:
        print(" -", u)
    print(f"\nดูไฟล์ตัวอย่าง response ได้ในโฟลเดอร์ ./{OUT_DIR}/")
    print("ให้เปิดดูว่าไฟล์ไหนมีรายการข่าว (title, symbol, publishDate) แล้วเอา URL pattern")
    print("ไปใส่ใน NEWS_API_URL ของ set_ca_dividend_scraper.py")


if __name__ == "__main__":
    main()
