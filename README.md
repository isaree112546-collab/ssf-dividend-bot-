# SET Corporate Action → SSF Dividend Bot

ระบบดึงข่าว Corporate Action (ปันผล) จากเว็บ SET ทุกวัน → กรองเฉพาะหุ้นที่มี Single
Stock Futures (SSF) บน TFEX → ดึงวันที่ประกาศ / วันขึ้น XD / จำนวนเงินปันผล → เซฟเป็น CSV

## ⚠️ อ่านก่อนใช้งานจริง

เว็บ `set.or.th` เป็น React/Next.js SPA ข่าวไม่ได้อยู่ใน HTML ตรงๆ แต่โหลดผ่าน JSON API
เบื้องหลัง ผมไม่สามารถทดสอบยิง request จริงไปที่ `set.or.th` จากสภาพแวดล้อมของผมได้
(ติด network allowlist) จึงเตรียมโค้ดเป็น "โครง" ที่ต้องทำ 1 ขั้นตอนก่อนใช้งานจริง:

1. รัน `discover_set_news_api.py` เพื่อดูว่า endpoint ที่แท้จริงคืออะไร
2. เอา endpoint/field names ที่เจอ ไปแก้ในฟังก์ชัน `fetch_news_via_api()` ของ
   `set_ca_dividend_scraper.py` (มีคอมเมนต์ `TODO` บอกจุดที่ต้องแก้ชัดเจน)
3. ถ้าหา JSON API ไม่เจอเลย สคริปต์จะ fallback ไปใช้ `fetch_news_via_dom()` ซึ่งต้อง
   ปรับ CSS selector ให้ตรงกับโครงสร้างจริงเช่นกัน (เปิด Chrome DevTools → Elements
   ดูว่าการ์ดข่าวแต่ละอันใช้ class อะไร)

เหตุผลที่ทำแบบนี้: ถ้าผมเดา endpoint/selector มั่วๆ โดยไม่ได้ทดสอบ สคริปต์จะพังตั้งแต่วันแรก
การให้เครื่องมือ "ดัก" network traffic จริงแล้วให้คุณ verify ครั้งเดียว จะน่าเชื่อถือกว่ามาก

## ติดตั้ง

```bash
pip install -r requirements.txt
playwright install chromium
```

## ขั้นตอนตั้งค่าครั้งแรก

```bash
# 1. หา JSON API endpoint จริงของหน้าข่าว SET
python discover_set_news_api.py
# -> ดูไฟล์ใน ./discovered/*.json แล้วแก้ fetch_news_via_api() ตามที่เจอ

# 2. ดึงรายชื่อหุ้นที่มี Single Stock Futures จาก TFEX
python get_ssf_underlyings.py
# -> ได้ไฟล์ ssf_underlyings.txt (ตรวจสอบด้วยตาก่อนใช้จริง)
```

## รันทุกวัน

```bash
python set_ca_dividend_scraper.py                 # ดึงข่าววันนี้
python set_ca_dividend_scraper.py --date 2026-09-08  # ดึงข่าวย้อนหลังวันที่ระบุ
```

ผลลัพธ์จะอยู่ที่ `output/YYYY-MM-DD_ca_dividend_ssf.csv` มีคอลัมน์:

| คอลัมน์ | ความหมาย |
|---|---|
| symbol | ชื่อย่อหุ้น |
| company_name | ชื่อบริษัท |
| announce_date | วันที่ประกาศข่าว |
| xd_date | วันที่ขึ้นเครื่องหมาย XD |
| dividend_type | ประเภทปันผล (ปกติ/พิเศษ/หุ้นปันผล) |
| dividend_amount_baht | จำนวนเงินปันผลต่อหุ้น (บาท) |
| subject | หัวข้อข่าวเต็ม |
| source_url | ลิงก์ข่าวต้นทาง |

## ทำให้รันบนเว็บอัตโนมัติด้วย GitHub Actions (ไม่ต้องเปิดเครื่องตัวเองเลย)

วิธีนี้จะให้ระบบรันเองบนเซิร์ฟเวอร์ของ GitHub (ฟรี) ทุกวัน 08:00 และ 19:00 (เวลาไทย) โดย
**ไม่ต้องเปิด Mac ทิ้งไว้** และได้ **ลิงก์เว็บ dashboard ถาวร** เปิดดูจากที่ไหนก็ได้

> ก่อนเริ่ม ต้องรัน `discover_set_news_api.py` บนเครื่องตัวเอง 1 ครั้งให้เสร็จก่อน (ตามหัวข้อ
> ด้านบน) เพื่อให้ `fetch_news_via_api()` ดึงข้อมูลจริงได้แล้ว ไม่งั้นต่อให้ตั้ง GitHub
> เสร็จ ระบบก็จะยังไม่ได้ข้อมูลจริงอยู่ดี

### ขั้นตอนที่ 1 — สร้างบัญชี GitHub (ถ้ายังไม่มี)

เข้า https://github.com/signup สมัครฟรี

### ขั้นตอนที่ 2 — สร้าง Repository ใหม่

1. คลิก **+** มุมขวาบน → **New repository**
2. ตั้งชื่อ เช่น `ssf-dividend-bot`
3. เลือก **Public** (จำเป็นสำหรับใช้ GitHub Pages ฟรี — ข้อมูลที่อยู่ในนี้เป็นแค่ข่าวปันผล
   ที่เป็นข้อมูลสาธารณะอยู่แล้ว ไม่มีอะไรเป็นความลับ ตัวรหัสผ่านจะเก็บแยกเป็น "Secrets"
   ซึ่งไม่มีใครมองเห็นได้แม้ repo จะเป็น public)
4. กด **Create repository**

### ขั้นตอนที่ 3 — อัปโหลดไฟล์ทั้งหมด (ลากวาง ไม่ต้องใช้คำสั่ง git)

1. ในหน้า repo ที่เพิ่งสร้าง คลิก **uploading an existing file**
2. ลากไฟล์/โฟลเดอร์ทั้งหมดจาก `set_ssf_dividend_bot` เข้าไป **ยกเว้นไฟล์ `.env`** (ถ้ามี —
   ไฟล์นี้มีรหัสผ่านอยู่ ห้ามอัปโหลดขึ้น GitHub เด็ดขาด)
3. ต้องได้โฟลเดอร์ `.github/workflows/daily.yml` ติดไปด้วย (คือตัวสั่งให้รันอัตโนมัติ) —
   ถ้าลากทั้งโฟลเดอร์แม่เข้าไปเลยจะติดไปเองอัตโนมัติ
4. เลื่อนลงล่าง กด **Commit changes**

### ขั้นตอนที่ 4 — ตั้งค่ารหัสผ่านแบบปลอดภัย (Secrets)

1. ไปที่แท็บ **Settings** ของ repo → เมนูซ้าย **Secrets and variables** → **Actions**
2. กด **New repository secret** สร้างทีละอัน 3 ตัว:

   | Name | Value |
   |---|---|
   | `SMTP_USER` | อีเมล Gmail ของคุณ เช่น `isaree112546@gmail.com` |
   | `SMTP_PASSWORD` | รหัส App Password 16 หลัก |
   | `ALERT_TO` | `isaree112546@gmail.com` |

   ค่าพวกนี้จะถูกเข้ารหัสไว้ ไม่มีใครมองเห็นได้แม้แต่ตัวคุณเอง (หลังบันทึกแล้วจะดูค่าเดิม
   ไม่ได้ ต้องลบสร้างใหม่ถ้าจำผิด)

### ขั้นตอนที่ 5 — เปิดใช้งาน GitHub Pages (สำหรับ dashboard)

1. ไปที่ **Settings** → เมนูซ้าย **Pages**
2. หัวข้อ **Build and deployment** → Source เลือก **Deploy from a branch**
3. Branch เลือก **main** และโฟลเดอร์เลือก **/ (root)** → กด **Save**
4. รอ 1-2 นาที จะได้ลิงก์เว็บ เช่น
   `https://ชื่อบัญชีคุณ.github.io/ssf-dividend-bot/dividend_alert_dashboard.html`
   → bookmark ลิงก์นี้ไว้เปิดดูได้ทุกวัน

### ขั้นตอนที่ 6 — ทดสอบรันด้วยมือก่อน (ไม่ต้องรอถึงเวลาจริง)

1. ไปที่แท็บ **Actions** ของ repo
2. คลิก workflow ชื่อ **Daily SET SSF Dividend Check** ทางซ้าย
3. กด **Run workflow** (ปุ่มสีเทาด้านขวา) → กดยืนยันอีกที
4. รอสัก 1-2 นาที รีเฟรชหน้าดู ถ้าขึ้นเครื่องหมาย ✅ สีเขียว แสดงว่าสำเร็จ (คลิกเข้าไปดู log
   แต่ละขั้นตอนได้ถ้าอยากรู้รายละเอียด)
5. เช็คอีเมล isaree112546@gmail.com และเปิดลิงก์ dashboard จากขั้นตอนที่ 5 ดู

หลังจากนี้ระบบจะรันเองอัตโนมัติทุกวัน 08:00 และ 19:00 (เวลาไทย) ตลอดไป โดยไม่ต้องทำอะไร
เพิ่มเลย ปิด Mac ได้ตามปกติ

## ทำให้รันบนเครื่องตัวเองอัตโนมัติ (ทางเลือก ถ้าไม่อยากใช้ GitHub)

### ขั้นตอนที่ 1 — ตั้งค่าไฟล์เก็บรหัสผ่าน (ทำครั้งเดียว)

cron รันแบบไม่มีค่าที่คุณเคยพิมพ์ `export SMTP_...` ไว้ใน Terminal (ค่านั้นหายไปทันทีที่ปิด
หน้าต่าง) ต้องเก็บไว้ในไฟล์ `.env` แทน:

```bash
cp .env.example .env
open -e .env        # เปิดไฟล์ด้วย TextEdit บน Mac (หรือใช้ nano .env ก็ได้)
```

แก้ค่าในไฟล์ `.env` ให้เป็นของจริง (SMTP_PASSWORD ใส่ App Password 16 หลัก) แล้วเซฟ

> ⚠️ ไฟล์ `.env` มีรหัสผ่านอยู่ข้างใน **ห้ามส่งไฟล์นี้ให้ใคร ห้ามอัปโหลดขึ้น GitHub หรือที่ไหน**

### ขั้นตอนที่ 2 — ทดสอบรันด้วยมือก่อน

```bash
chmod +x run_daily.sh
./run_daily.sh
```

ถ้าขึ้น "ส่งอีเมลไปที่ [...] เรียบร้อย" แสดงว่าใช้ได้แล้ว ค่อยไปตั้ง cron ต่อ

### ขั้นตอนที่ 3 — ตั้ง cron ให้รันเอง 08:00 และ 19:00 ทุกวัน

```bash
crontab -e
```

จะเปิดโปรแกรมแก้ไขข้อความ (อาจเป็น vi/nano) เพิ่มบรรทัดนี้ 2 บรรทัดต่อท้าย
(**แก้ path ให้ตรงกับที่คุณเก็บโฟลเดอร์ไว้จริง** เช่น `/Users/seareen/Downloads/set_ssf_dividend_bot`):

```bash
0 8 * * * /Users/seareen/Downloads/set_ssf_dividend_bot/run_daily.sh >> /Users/seareen/Downloads/set_ssf_dividend_bot/log.txt 2>&1
0 19 * * * /Users/seareen/Downloads/set_ssf_dividend_bot/run_daily.sh >> /Users/seareen/Downloads/set_ssf_dividend_bot/log.txt 2>&1
```

ความหมาย: `0 8 * * *` = ทุกวัน เวลา 08:00 น. ตรง, `0 19 * * *` = ทุกวัน เวลา 19:00 น. ตรง

ถ้าใช้ **vi** (ค่าเริ่มต้นบน Mac): กด `i` เพื่อพิมพ์ได้ → พิมพ์ 2 บรรทัดด้านบน → กด `Esc` →
พิมพ์ `:wq` → กด Enter เพื่อบันทึกและออก

เช็คว่าตั้งสำเร็จหรือยัง:
```bash
crontab -l
```
ถ้าเห็น 2 บรรทัดที่เพิ่งเพิ่มไป แสดงว่าตั้งเรียบร้อยแล้ว ระบบจะรันเองทุกวัน 08:00 และ 19:00
โดยไม่ต้องเปิด Terminal พิมพ์อะไรอีกเลย (แค่ต้องเปิดเครื่อง Mac ทิ้งไว้ ไม่ปิดเครื่อง/sleep
ในเวลานั้น cron ถึงจะรันได้)

ดู log ว่ารันสำเร็จไหมได้ที่ไฟล์ `log.txt` ในโฟลเดอร์เดียวกัน

## ตั้งให้รันอัตโนมัติทุกวัน (cron บน Linux/Mac) — แบบรันคำสั่งตรง (ไม่ผ่าน run_daily.sh)

```bash
crontab -e
# รันทุกวันเวลา 18:30 (หลังตลาดปิดและข่าวเย็นออกครบ)
30 18 * * 1-5 cd /path/to/set_ssf_dividend_bot && /usr/bin/python3 set_ca_dividend_scraper.py >> log.txt 2>&1
```

บน Windows ใช้ **Task Scheduler** สร้าง task รันคำสั่งเดียวกันทุกวันจันทร์-ศุกร์

## จุดที่ควรตรวจสอบ/ปรับเป็นระยะ

- **SSF underlying list** — TFEX ปรับ list ปีละ ~2 ครั้ง ควรรัน `get_ssf_underlyings.py`
  ใหม่ทุกต้นเดือน หรือเมื่อมีประกาศเพิ่ม/ถอนหุ้นอ้างอิง
- **Regex ดึง XD date / จำนวนปันผล** — ข้อความประกาศ CA ของแต่ละบริษัทอาจใช้ถ้อยคำ
  ต่างกันเล็กน้อย (เช่น "วันกำหนดรายชื่อผู้ถือหุ้นที่มีสิทธิ" vs "Record Date")
  ถ้าเจอแถวที่ `xd_date` หรือ `dividend_amount_baht` ว่าง ให้เปิด `source_url` ไปดูข้อความจริง
  แล้วเพิ่ม pattern ใน `XD_PATTERNS` / `DIVIDEND_AMOUNT_PATTERNS`
- **Block Trade eligibility** — สคริปต์ถือว่า "อยู่ใน SSF list = เล่น Block Trade ได้"
  ซึ่งเป็นจริงตามกติกา TFEX ทั่วไป แต่ถ้าต้องการเช็คกฎ/ขนาดขั้นต่ำเฉพาะตัว ให้ดู
  ประกาศ TFEX เรื่อง Block Trade เพิ่มเติมที่
  https://www.tfex.co.th/en/market-data/daily-market-quotation/block-trade

## เปิดดูผลลัพธ์ผ่านหน้าเว็บ (dashboard) แบบโหลดอัตโนมัติ

`dividend_alert_dashboard.html` จะพยายามโหลด `output/latest.csv` **อัตโนมัติทุกครั้งที่เปิดหน้า**
(และรีเฟรชเองทุก 5 นาที) — `set_ca_dividend_scraper.py` จะเซฟไฟล์ `output/latest.csv`
ทับของเดิมทุกครั้งที่รันเสร็จ ให้อัตโนมัติแล้ว

**ข้อสำคัญ**: การโหลดอัตโนมัตินี้ต้องเปิดผ่าน **local web server** ไม่ใช่ดับเบิลคลิกเปิดไฟล์ตรงๆ
(เบราว์เซอร์จะบล็อกการอ่านไฟล์อื่นถ้าเปิดแบบ `file://`) วิธีเปิด:

```bash
cd /path/to/set_ssf_dividend_bot
python3 -m http.server 8000
```

แล้วเปิดเบราว์เซอร์ไปที่ `http://localhost:8000/dividend_alert_dashboard.html`
— ทิ้งหน้าต่าง terminal นี้ไว้ (อย่าปิด) ตลอดเวลาที่ต้องการดู dashboard

ถ้าไม่สะดวกรัน local server ก็ยังลากไฟล์ CSV มาวางที่ช่องอัปโหลดด้านบนแทนได้เหมือนเดิม
(ปุ่ม "รีเฟรชตอนนี้" ที่แถบสถานะใช้สั่งโหลดซ้ำด้วยมือได้เช่นกัน)

### ทำให้ทุกอย่างรันเองตอนเปิดเครื่อง (ไม่ต้องพิมพ์คำสั่งทุกวัน)

ผูก 3 อย่างเข้าด้วยกันด้วย cron:
```bash
crontab -e
```
```bash
# ดึงข่าว + อัปเดต output/latest.csv ทุกวันเวลา 18:30
30 18 * * 1-5 cd /path/to/set_ssf_dividend_bot && /usr/bin/python3 set_ca_dividend_scraper.py >> log.txt 2>&1

# เปิด local server ทิ้งไว้ตลอด (รันครั้งเดียวตอนเปิดเครื่อง ไม่ต้องรันซ้ำ)
@reboot cd /path/to/set_ssf_dividend_bot && /usr/bin/python3 -m http.server 8000 >> server.log 2>&1
```
จากนั้น bookmark `http://localhost:8000/dividend_alert_dashboard.html` ไว้ในเบราว์เซอร์
เปิดดูเมื่อไหร่ก็เห็นข้อมูลล่าสุดของวันนั้นทันที ไม่ต้องทำอะไรเพิ่มเลย

## ส่ง Email สรุปทุกวัน (send_email_alert.py)

หลังจาก `set_ca_dividend_scraper.py` สร้างไฟล์ CSV ของวันนั้นแล้ว ให้รัน
`send_email_alert.py` ต่อ เพื่อส่งอีเมลสรุปแบบตาราง พร้อมไฮไลต์ตัวที่ขึ้น XD
ภายใน 3 วัน (สีแดง)

### ตั้งค่าครั้งแรก

1. ถ้าใช้ Gmail ต้องสร้าง **App Password** ก่อน (รหัสผ่าน Gmail ปกติจะใช้ไม่ได้):
   - เข้า https://myaccount.google.com/security
   - เปิด 2-Step Verification ให้เรียบร้อยก่อน (ถ้ายังไม่เปิด)
   - ไปที่ "App passwords" → สร้างรหัสใหม่ → คัดลอกรหัส 16 หลักที่ได้
2. ตั้งค่า environment variables (ตัวอย่างบน Linux/Mac ใส่ใน `~/.bashrc`):

```bash
export SMTP_HOST=smtp.gmail.com
export SMTP_PORT=587
export SMTP_USER=yourname@gmail.com
export SMTP_PASSWORD="xxxx xxxx xxxx xxxx"   # App Password 16 หลัก
export ALERT_TO=me@example.com,team@example.com
```

บน Windows ตั้งผ่าน System Properties → Environment Variables หรือใช้ PowerShell:
```powershell
setx SMTP_HOST "smtp.gmail.com"
setx SMTP_PORT "587"
setx SMTP_USER "yourname@gmail.com"
setx SMTP_PASSWORD "xxxx xxxx xxxx xxxx"
setx ALERT_TO "me@example.com"
```
(ปิด-เปิด terminal ใหม่หลังตั้งค่าด้วย `setx`)

> ใช้ผู้ให้บริการอีเมลอื่นก็ได้ (Outlook, บริษัทตัวเอง ฯลฯ) แค่เปลี่ยน `SMTP_HOST`/`SMTP_PORT`
> ให้ตรงกับผู้ให้บริการนั้น

ผู้รับอีเมลตั้งไว้เป็น **isaree112546@gmail.com** เป็นค่าเริ่มต้นแล้ว (ทั้งอีเมลแจ้งเตือนทันที
และอีเมลสรุปประจำวัน) ถ้าต้องการเปลี่ยน แก้ได้ 2 ทาง:
- ตั้ง environment variable `ALERT_TO` (จะ override ค่าเริ่มต้นทันที) หรือ
- แก้ค่า `DEFAULT_ALERT_TO` ที่ต้นไฟล์ `send_email_alert.py`

### แจ้งเตือนทันทีที่เจอ (ไม่ต้องตั้งค่าเพิ่ม)

`set_ca_dividend_scraper.py` จะเรียก `send_instant_alert()` ให้อัตโนมัติทันทีที่เจอหุ้น
SSF ที่ประกาศปันผลแต่ละตัว (ระหว่างที่กำลังดึงข้อมูลอยู่) — แค่ตั้งค่า SMTP ตามด้านบนไว้
ก็จะได้อีเมลทีละฉบับต่อ 1 ข่าวที่เจอ โดยไม่ต้องรันคำสั่งเพิ่ม ถ้ายังไม่ได้ตั้งค่า SMTP
สคริปต์จะข้ามส่วนนี้ไปเฉยๆ ไม่ทำให้การดึงข้อมูลพัง

### รันด้วยมือ (ทดสอบ)

```bash
python send_email_alert.py --date 2026-09-08
```

ถ้าไม่มีรายการที่เข้าเงื่อนไขในวันนั้น สคริปต์จะ **ข้ามการส่ง** อัตโนมัติ (กัน spam อีเมลตัวเอง
ทุกวันที่ไม่มีข่าว) ถ้าอยากให้ส่งทุกวันแม้ไม่มีรายการ ใส่ flag `--send-empty`

### ผูกเข้ากับ cron ให้รันต่อกันอัตโนมัติทุกวัน

```bash
crontab -e
```
เพิ่มบรรทัดนี้ (รันตอน 18:30 ทุกวันจันทร์–ศุกร์ หลัง scraper เสร็จ):
```bash
30 18 * * 1-5 cd /path/to/set_ssf_dividend_bot && \
  /usr/bin/python3 set_ca_dividend_scraper.py >> log.txt 2>&1 && \
  /usr/bin/python3 send_email_alert.py >> log.txt 2>&1
```

ระบบจะ: ดึงข่าว → กรอง SSF+ปันผล → เซฟ CSV → ส่งอีเมลสรุปทันที ในคำสั่งเดียว

## ตั้งค่า LINE Messaging API

LINE Notify (บริการเดิมที่ยิงข้อความเข้า LINE ง่ายๆ ด้วย token ตัวเดียว) **เลิกให้บริการไปแล้ว
ตั้งแต่ปี 2025** ตอนนี้ต้องใช้ **LINE Messaging API** แทน ซึ่งมีขั้นตอนมากกว่าเดิม แต่ทำครั้งเดียว
แล้วใช้ได้ยาว

### ขั้นตอนที่ 1 — สร้าง Messaging API Channel

1. เข้า https://developers.line.biz/console/ แล้วล็อกอินด้วยบัญชี LINE ของคุณ
2. สร้าง **Provider** ใหม่ (ตั้งชื่ออะไรก็ได้ เช่น "MyAlerts")
3. ใน Provider นั้น กด **Create a new channel** → เลือก **Messaging API**
4. กรอกข้อมูล channel (ชื่อ, หมวดหมู่, คำอธิบาย) ตามที่ระบบขอ
5. หลังสร้างเสร็จ เข้าไปที่แท็บ **Messaging API** ของ channel นั้น:
   - จะเห็น **QR code** ของบัญชีบอท → สแกนด้วยแอป LINE เพื่อ **เพิ่มเป็นเพื่อน**
   - เลื่อนหาปุ่ม **Issue** ใต้หัวข้อ "Channel access token (long-lived)" → กด issue
     แล้วคัดลอกค่าที่ได้ → นี่คือ `LINE_CHANNEL_ACCESS_TOKEN`
   - ปิด **Auto-reply messages** และ **Greeting messages** ในแท็บ LINE Official Account
     Manager ได้ถ้าไม่อยากให้บอทตอบกลับอัตโนมัติ

### ขั้นตอนที่ 2 — หา userId ของคุณ (ต้องทำ 1 ครั้ง)

Messaging API ไม่มีทางรู้ userId ของคุณเอง ต้องดักจาก webhook ตอนที่คุณทักบอทครั้งแรก:

```bash
pip install flask pyngrok
python line_get_user_id.py
```

สคริปต์จะเปิด ngrok tunnel และ print URL ออกมา (เช่น `https://xxxx.ngrok-free.app`) ให้ทำต่อ:

1. เอา URL นั้น + `/webhook` (เช่น `https://xxxx.ngrok-free.app/webhook`) ไปวางที่
   Messaging API tab → **Webhook URL** → กด **Verify** ให้ขึ้น Success → เปิด
   **Use webhook** เป็น ON
2. เปิดแอป LINE ทักข้อความอะไรก็ได้ไปหาบอทที่เพิ่มเป็นเพื่อนไว้
3. userId จะโผล่ในหน้าจอ terminal ทันที → คัดลอกไปตั้งเป็น `LINE_USER_ID`
4. กด Ctrl+C ปิดสคริปต์นี้ได้เลย ใช้ครั้งเดียวพอ

### ขั้นตอนที่ 3 — ตั้ง environment variables

```bash
export LINE_CHANNEL_ACCESS_TOKEN="ค่าที่คัดลอกจากขั้นตอนที่ 1"
export LINE_USER_ID="ค่าที่ได้จากขั้นตอนที่ 2"
```

### ทดสอบส่งสรุปประจำวัน

```bash
python send_line_alert.py --date 2026-09-08
```

`set_ca_dividend_scraper.py` จะยิงแจ้งเตือนทันทีเข้า LINE ให้อัตโนมัติทุกครั้งที่เจอหุ้น SSF
ที่ประกาศปันผล (คู่ขนานไปกับอีเมล) โดยไม่ต้องรันคำสั่งเพิ่ม — ถ้ายังไม่ได้ตั้งค่า
`LINE_CHANNEL_ACCESS_TOKEN`/`LINE_USER_ID` ก็จะแค่ข้ามส่วนนี้ไปเฉยๆ

### ผูกเข้า cron ให้ครบ (email + LINE) ทุกวัน

```bash
30 18 * * 1-5 cd /path/to/set_ssf_dividend_bot && \
  /usr/bin/python3 set_ca_dividend_scraper.py >> log.txt 2>&1 && \
  /usr/bin/python3 send_email_alert.py >> log.txt 2>&1 && \
  /usr/bin/python3 send_line_alert.py >> log.txt 2>&1
```

## ทางเลือกที่แม่นยำกว่า (มีค่าใช้จ่าย)

ถ้าต้องการความแม่นยำ/เสถียรระดับ production จริงๆ SET มีบริการ API ทางการชื่อ
**SMART Marketplace** ที่ให้ข้อมูล Corporate Action (รวมเงินปันผล) เป็น JSON โดยตรง
ไม่ต้อง scrape เว็บเลย สมัครได้ที่ https://www.set.or.th/smartmarketplace
(มีค่าบริการรายเดือน แต่ข้อมูลตรง โครงสร้างชัดเจน ไม่ต้องกังวลเว็บเปลี่ยนหน้าตา)
