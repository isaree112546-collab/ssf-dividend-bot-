"""
line_get_user_id.py
=====================
ตัวช่วย "ครั้งเดียว" สำหรับหา LINE userId ของคุณ ซึ่งจำเป็นต้องใช้ในการส่ง Push Message
ผ่าน LINE Messaging API (ต่างจาก LINE Notify เดิมที่เลิกให้บริการไปแล้ว — Messaging API
ไม่มีทางรู้ userId ของคุณ นอกจากให้คุณทักบอทมา 1 ครั้งแล้วดักอ่านจาก webhook)

ก่อนรันไฟล์นี้ ต้องทำตามขั้นตอนใน README.md หัวข้อ "ตั้งค่า LINE Messaging API" ให้ครบก่อน
(สร้าง Channel, ได้ Channel Access Token, เพิ่มบอทเป็นเพื่อน)

วิธีใช้:
    pip install flask pyngrok
    python line_get_user_id.py
    -> จะเปิด ngrok tunnel ให้อัตโนมัติ แล้ว print URL ออกมา (เช่น https://xxxx.ngrok-free.app)
    -> เอา URL นั้น + "/webhook" ไปวางใน LINE Developers Console
       (Messaging API tab -> Webhook settings -> Webhook URL) แล้วกด "Verify" และเปิด
       "Use webhook" ให้เป็น ON
    -> เปิดแอป LINE ทักข้อความอะไรก็ได้ไปหาบอทของคุณ (บัญชีที่เพิ่มเป็นเพื่อนไว้)
    -> userId ของคุณจะโผล่ขึ้นมาในหน้าจอ terminal ทันที ก็อปไปใส่ env var LINE_USER_ID
    -> กด Ctrl+C ปิดสคริปต์นี้ได้เลย (ใช้ครั้งเดียวพอ ไม่ต้องเปิดทิ้งไว้)
"""

from flask import Flask, request, jsonify

app = Flask(__name__)


@app.route("/webhook", methods=["POST"])
def webhook():
    body = request.get_json(silent=True) or {}
    for event in body.get("events", []):
        source = event.get("source", {})
        user_id = source.get("userId")
        if user_id:
            print("\n" + "=" * 50)
            print(f"เจอ userId ของคุณแล้ว: {user_id}")
            print("เอาไปตั้งเป็น environment variable ดังนี้:")
            print(f'   export LINE_USER_ID="{user_id}"')
            print("=" * 50 + "\n")
    return jsonify({"status": "ok"})


@app.route("/", methods=["GET"])
def health():
    return "LINE user-id capture server is running. Waiting for a message..."


def main():
    try:
        from pyngrok import ngrok
    except ImportError:
        print("กรุณาติดตั้งก่อน: pip install flask pyngrok")
        return

    public_url = ngrok.connect(5000, "http")
    print(f"\nเปิด tunnel แล้วที่: {public_url}")
    print(f"เอา Webhook URL นี้ไปตั้งใน LINE Developers Console: {public_url}/webhook")
    print("จากนั้นเปิดแอป LINE ทักข้อความไปหาบอทของคุณ แล้วรอดู userId ที่นี่...\n")

    app.run(port=5000)


if __name__ == "__main__":
    main()
