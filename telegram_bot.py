"""Long-polling Telegram bot for the Lunch Expense App.

Run as a separate process: ``python telegram_bot.py``.
The bot only accepts private chats and links each chat using a one-time code
generated from the user's Profile page (never share your password in chat!).
"""
import json
import os
import re
import time
from datetime import timezone
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from dotenv import load_dotenv

load_dotenv()

from app import app
from models import (
    Expense,
    MAX_MONEY_VALUE,
    Menu,
    Restaurant,
    SYSTEM_RESTAURANT_NAMES,
    TelegramLink,
    TelegramLinkCode,
    ZERO_MONEY,
    bangkok_today,
    db,
    to_decimal,
    utc_now,
)


TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
API = f"https://api.telegram.org/bot{TOKEN}" if TOKEN else None
HELP = (
    "สวัสดีครับ ผมช่วยบันทึกค่าอาหารได้\n\n"
    "1) เชื่อมบัญชี (ปลอดภัย): สร้างรหัส 6 หลักในหน้าโปรไฟล์ของเว็บ แล้วส่ง /link รหัส\n"
    "2) บันทึก: ข้าวกะเพรา 55\n"
    "3) คำสั่งดูยอด: /today, /budget, /summary\n"
    "4) ยกเลิกรายการล่าสุด: /undo\n\n"
    "คำสั่งอื่น: /help, /unlink\n"
    "กรุณาใช้ในแชตส่วนตัวกับบอทเท่านั้น"
)


def telegram(method, payload=None):
    data = urlencode(payload or {}).encode()
    request = Request(f"{API}/{method}", data=data)
    with urlopen(request, timeout=35) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not result.get("ok"):
        raise RuntimeError(result.get("description", "Telegram API error"))
    return result["result"]


def reply(chat_id, text):
    telegram("sendMessage", {"chat_id": chat_id, "text": text})


def default_menu():
    restaurant_name = SYSTEM_RESTAURANT_NAMES[1]
    restaurant = Restaurant.query.filter_by(name=restaurant_name).first()
    if not restaurant:
        restaurant = Restaurant(name=restaurant_name)
        db.session.add(restaurant)
        db.session.flush()
    menu = Menu.query.filter_by(restaurant_id=restaurant.id, menu_name="บันทึกผ่าน Telegram").first()
    if not menu:
        menu = Menu(restaurant_id=restaurant.id, menu_name="บันทึกผ่าน Telegram", price=ZERO_MONEY)
        db.session.add(menu)
        db.session.flush()
    return menu


def _infer_category(note: str) -> str:
    n = (note or "").lower()
    if any(k in n for k in ("ก๋วยเตี๋ยว", "บะหมี่", "เส้น", "ราดหน้า", "ผัดซีอิ๊ว")):
        return "noodle"
    if any(k in n for k in ("น้ำ", "ชา", "กาแฟ", "นม", "โกโก้", "โอวันติน")):
        return "drink"
    if any(k in n for k in ("ผลไม้", "แตงโม", "มะม่วง")):
        return "fruit"
    if any(k in n for k in ("ขนม", "ทอด", "ลูกชิ้น", "ไส้กรอก", "เฟรนช์ฟรายส์", "ปัง")):
        return "snack"
    return "rice"


def _is_expired(expires_at) -> bool:
    if expires_at is None:
        return True
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at < utc_now()


def _link_with_code(chat_id, code_raw):
    code = (code_raw or "").strip().upper()
    entry = TelegramLinkCode.query.filter_by(code=code, used_at=None).first()
    if not entry or _is_expired(entry.expires_at):
        reply(chat_id, "รหัสไม่ถูกต้องหรือหมดอายุแล้ว กรุณาสร้างรหัสใหม่จากหน้าโปรไฟล์ในเว็บ")
        return

    existing = TelegramLink.query.filter_by(chat_id=chat_id).first()
    old_link = TelegramLink.query.filter_by(user_id=entry.user_id).first()
    if existing:
        db.session.delete(existing)
    if old_link and (not existing or old_link.id != existing.id):
        db.session.delete(old_link)
    if existing or old_link:
        db.session.flush()

    entry.used_at = utc_now()
    db.session.add(TelegramLink(user_id=entry.user_id, chat_id=chat_id))
    db.session.commit()
    reply(chat_id, f"เชื่อมกับบัญชี {entry.user.username} สำเร็จแล้ว! ลองส่ง: ข้าวกะเพรา 55")


def handle_message(message):
    chat = message.get("chat", {})
    if chat.get("type") != "private":
        return
    chat_id = chat["id"]
    text = (message.get("text") or "").strip()
    if not text:
        reply(chat_id, "ส่งชื่อรายการและราคาได้ เช่น ข้าวมันไก่ 50")
        return

    if text.startswith("/start") or text == "/help":
        reply(chat_id, HELP)
        return
    if text == "/unlink":
        link = TelegramLink.query.filter_by(chat_id=chat_id).first()
        if link:
            db.session.delete(link)
            db.session.commit()
        reply(chat_id, "ยกเลิกการเชื่อมบัญชีแล้ว")
        return
    if text.startswith("/link"):
        parts = text.split()
        if len(parts) == 2:
            _link_with_code(chat_id, parts[1])
            return
        reply(
            chat_id,
            "เพื่อความปลอดภัย บอทไม่รับรหัสผ่านทางแชตแล้วครับ\n"
            "กรุณาไปที่หน้าโปรไฟล์ในเว็บ → กดสร้างรหัสเชื่อม Telegram → แล้วส่ง /link รหัส6หลัก",
        )
        return

    link = TelegramLink.query.filter_by(chat_id=chat_id).first()
    if not link:
        reply(chat_id, "กรุณาเชื่อมบัญชีก่อนด้วยรหัส 6 หลักจากหน้าโปรไฟล์ในเว็บ: /link รหัส")
        return

    today = bangkok_today()
    if text == "/today":
        total = to_decimal(
            db.session.query(db.func.sum(Expense.price)).filter(
                Expense.user_id == link.user_id,
                Expense.expense_date == today,
            ).scalar()
        )
        reply(chat_id, f"ยอดใช้จ่ายวันนี้ ({today.isoformat()}): {total:,.2f} บาท")
        return

    if text == "/budget":
        total = to_decimal(
            db.session.query(db.func.sum(Expense.price)).filter(
                Expense.user_id == link.user_id,
                Expense.expense_date == today,
            ).scalar()
        )
        daily = to_decimal(link.user.daily_budget)
        if daily <= ZERO_MONEY:
            reply(chat_id, f"วันนี้ใช้ไป {total:,.2f} บาท (ยังไม่ได้ตั้งงบรายวัน)")
        else:
            remaining = daily - total
            status = "เกินงบ" if remaining < ZERO_MONEY else "คงเหลือ"
            reply(
                chat_id,
                f"งบรายวัน: {daily:,.2f} บาท\n"
                f"ใช้ไปแล้ว: {total:,.2f} บาท\n"
                f"{status}: {abs(remaining):,.2f} บาท",
            )
        return

    if text == "/undo":
        latest = (
            Expense.query.filter_by(user_id=link.user_id)
            .order_by(Expense.created_at.desc(), Expense.id.desc())
            .first()
        )
        if not latest:
            reply(chat_id, "ยังไม่มีรายการให้ยกเลิกครับ")
            return
        desc = latest.note or (latest.menu.menu_name if latest.menu else "รายการ")
        price = to_decimal(latest.price)
        db.session.delete(latest)
        db.session.commit()
        reply(chat_id, f"ยกเลิกรายการล่าสุดแล้ว: {desc} ({price:,.2f} บาท)")
        return

    if text == "/summary":
        total = to_decimal(
            db.session.query(db.func.sum(Expense.price)).filter(
                Expense.user_id == link.user_id,
                db.extract("year", Expense.expense_date) == today.year,
                db.extract("month", Expense.expense_date) == today.month,
            ).scalar()
        )
        reply(chat_id, f"ยอดค่าอาหารเดือนนี้: {total:,.2f} บาท")
        return

    match = re.fullmatch(r"(.+?)\s+(\d+(?:\.\d{1,2})?)", text)
    if not match:
        reply(chat_id, "รูปแบบไม่ถูกต้อง ลองส่ง: ข้าวมันไก่ 50")
        return
    note, amount_raw = match.groups()
    note = note.strip()[:200]
    try:
        amount = to_decimal(amount_raw)
    except ValueError:
        reply(chat_id, "จำนวนเงินไม่ถูกต้องหรือมีค่าเกินขีดจำกัด (สูงสุด 9,999,999,999.99 บาท)")
        return
    if amount <= ZERO_MONEY:
        reply(chat_id, "ราคาต้องมากกว่า 0 บาท")
        return
    if amount > MAX_MONEY_VALUE:
        reply(chat_id, "ราคาต้องไม่เกิน 9,999,999,999.99 บาท")
        return
    menu = default_menu()
    expense = Expense(
        user_id=link.user_id,
        menu_id=menu.id,
        price=amount,
        category=_infer_category(note),
        note=note,
        expense_date=today,
    )
    db.session.add(expense)
    db.session.commit()
    reply(chat_id, f"บันทึก {note} {amount:,.2f} บาท เรียบร้อย")


def main():
    if not TOKEN:
        raise SystemExit("Missing TELEGRAM_BOT_TOKEN. Add it to .env first.")
    offset = None
    print("Telegram bot started")
    while True:
        try:
            payload = {"timeout": 30, "allowed_updates": json.dumps(["message"])}
            if offset is not None:
                payload["offset"] = offset
            for update in telegram("getUpdates", payload):
                offset = update["update_id"] + 1
                if "message" in update:
                    with app.app_context():
                        try:
                            handle_message(update["message"])
                        except Exception as error:
                            db.session.rollback()
                            print(f"Telegram message error: {error}")
        except (URLError, RuntimeError, OSError, json.JSONDecodeError, ValueError) as error:
            print(f"Telegram error: {error}; retrying in 5 seconds")
            time.sleep(5)
        except Exception as error:
            print(f"Unexpected Telegram polling error: {error}; retrying in 5 seconds")
            time.sleep(5)


if __name__ == "__main__":
    main()
