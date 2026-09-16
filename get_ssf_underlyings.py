"""
get_ssf_underlyings.py
=======================
ดึงรายชื่อ "หุ้นอ้างอิง" (underlying) ที่มี Single Stock Futures (SSF) ซื้อขายอยู่บน TFEX
แล้วเซฟเป็นไฟล์ text (หนึ่ง symbol ต่อบรรทัด) ให้ set_ca_dividend_scraper.py เรียกใช้กรองข่าว

หมายเหตุสำคัญ:
- รายชื่อ underlying ของ TFEX จะถูกทบทวน/ปรับปรุงปีละ ~2 ครั้ง (ราว มี.ค. และ ก.ย.)
  จึงไม่จำเป็นต้องรันสคริปต์นี้ทุกวัน รันทุกต้นเดือน หรือทุกครั้งที่มีประกาศเพิ่ม/ถอน SSF ก็พอ
- Single Stock Futures ทุกซีรีส์ใน TFEX สามารถทำ Block Trade ได้อยู่แล้ว (ไม่มีการแบ่งกลุ่มย่อยว่า
  ตัวไหนเทรด Block Trade ได้/ไม่ได้เป็นพิเศษ) ดังนั้น "อยู่ใน SSF list" = "เล่น Block Trade ได้"
  ถ้าต้องการเช็คขนาด Block Trade ขั้นต่ำ/กฎเพิ่มเติม ให้ดูประกาศ TFEX เรื่อง Block Trade เพิ่มเติม

วิธีใช้:
    python get_ssf_underlyings.py
    -> ได้ไฟล์ ssf_underlyings.txt
"""

import re
import io
import requests
import pdfplumber

# ลิงก์รายชื่อ underlying ที่ TFEX เผยแพร่ (หน้า contract specification มีลิงก์ดาวน์โหลด PDF นี้)
# ถ้าลิงก์นี้เปลี่ยน ให้เข้า https://www.tfex.co.th/en/products/equity/single-stock-futures/contract-specification
# แล้วหาไฟล์ "List of underlying stocks" อันล่าสุด มาแทน URL ด้านล่าง
SSF_LIST_PDF_URL = "https://media.tfex.co.th/tfex/Documents/2023/Feb/Underlying_EN_17082021.pdf"

OUTPUT_FILE = "ssf_underlyings.txt"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}


def fetch_pdf_bytes(url: str) -> bytes:
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.content


def extract_symbols_from_pdf(pdf_bytes: bytes) -> list[str]:
    symbols = set()
    # ตัว symbol หุ้นไทยเป็นอักษรพิมพ์ใหญ่ A-Z, ตัวเลข, จุด, "&" ยาว 2-10 ตัวอักษร
    pattern = re.compile(r"\b[A-Z][A-Z0-9&\-]{1,9}\b")
    stop_words = {
        "SET", "TFEX", "SSF", "TB", "NO", "LIST", "OF", "UNDERLYING",
        "STOCKS", "STOCK", "FUTURES", "SINGLE", "PAGE", "TABLE",
    }
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            for m in pattern.findall(text):
                if m not in stop_words and not m.isdigit():
                    symbols.add(m)
    return sorted(symbols)


def main():
    print(f"Downloading SSF underlying list: {SSF_LIST_PDF_URL}")
    pdf_bytes = fetch_pdf_bytes(SSF_LIST_PDF_URL)
    symbols = extract_symbols_from_pdf(pdf_bytes)

    if not symbols:
        raise RuntimeError(
            "ไม่พบรายชื่อ symbol ในไฟล์ PDF — โครงสร้างไฟล์อาจเปลี่ยน "
            "กรุณาเปิดไฟล์ PDF ด้วยตาดูโครงสร้างแล้วปรับ regex ใน extract_symbols_from_pdf()"
        )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for s in symbols:
            f.write(s + "\n")

    print(f"บันทึก {len(symbols)} symbols ลงไฟล์ {OUTPUT_FILE}")
    print("ตัวอย่าง:", symbols[:15])
    print(
        "\n*** กรุณาเปิดไฟล์ ssf_underlyings.txt ตรวจสอบความถูกต้องด้วยตาก่อนใช้งานจริง ***\n"
        "*** เทียบกับหน้า https://www.tfex.co.th/en/products/equity/single-stock-futures/market-data ***"
    )


if __name__ == "__main__":
    main()
