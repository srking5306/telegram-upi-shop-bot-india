"""
Free Telegram Shop Bot with Automatic UPI Payment Verification.
Powered by SR King FamPay Gateway (https://fampaygateway.lovable.app).
"""

import os
import sqlite3
import threading
import time
import requests
import telebot
from dotenv import load_dotenv
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup

load_dotenv()

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GATEWAY_CODE = os.environ["FAMPAY_GATEWAY_CODE"].strip().upper()
BOT_USERNAME = os.environ["BOT_USERNAME"].lstrip("@")
GATEWAY_BASE = "https://fampaygateway.lovable.app"

PRODUCTS = {
    "starter": {"name": "Starter Digital Pack", "price": 49, "reward": "Here is your Starter access link: https://example.com/starter"},
    "pro": {"name": "Pro Digital Pack", "price": 199, "reward": "Here is your Pro access link: https://example.com/pro"},
}

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

db = sqlite3.connect("orders.db", check_same_thread=False)
db_lock = threading.Lock()
with db_lock:
    db.execute(
        "CREATE TABLE IF NOT EXISTS orders (order_id TEXT PRIMARY KEY, user_id INTEGER, product_key TEXT, amount REAL, delivered INTEGER DEFAULT 0)"
    )
    db.commit()


def build_pay_link(amount: float, order_id: str) -> str:
    return_url = f"https://t.me/{BOT_USERNAME}?start=paid_{order_id}"
    return f"{GATEWAY_BASE}/pay/{GATEWAY_CODE}/{amount}?order_id={order_id}&redirect_url={return_url}"


def is_order_paid(order_id: str, expected_amount: float) -> bool:
    try:
        r = requests.get(
            f"{GATEWAY_BASE}/api/public/order",
            params={"code": GATEWAY_CODE, "order_id": order_id},
            timeout=15,
        )
        data = r.json()
        return data.get("paid") is True and expected_amount <= float(data.get("amount", 0)) <= expected_amount + 0.50
    except Exception:
        return False


def fulfill_if_paid(order_id: str, chat_id: int) -> bool:
    with db_lock:
        row = db.execute("SELECT user_id, product_key, amount, delivered FROM orders WHERE order_id = ?", (order_id,)).fetchone()
    if not row:
        return False
    _, product_key, amount, delivered = row
    if delivered:
        return True
    if not is_order_paid(order_id, float(amount)):
        return False
    with db_lock:
        cur = db.execute("UPDATE orders SET delivered = 1 WHERE order_id = ? AND delivered = 0", (order_id,))
        db.commit()
        if cur.rowcount == 0:
            return True
    product = PRODUCTS[product_key]
    bot.send_message(chat_id, f"✅ <b>Payment verified!</b>\n\nOrder: <code>{order_id}</code>\n{product['reward']}")
    return True


def poll_in_background(order_id: str, chat_id: int) -> None:
    deadline = time.time() + 320
    while time.time() < deadline:
        if fulfill_if_paid(order_id, chat_id):
            return
        time.sleep(5)


@bot.message_handler(commands=["start"])
def handle_start(message):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2 and parts[1].startswith("paid_"):
        order_id = parts[1][5:].strip()
        if not fulfill_if_paid(order_id, message.chat.id):
            bot.reply_to(message, "⏳ Payment not confirmed yet. Wait a few seconds and tap /start again.")
        return

    kb = InlineKeyboardMarkup()
    for key, p in PRODUCTS.items():
        kb.add(InlineKeyboardButton(f"Buy {p['name']} — ₹{p['price']}", callback_data=f"buy:{key}"))
    bot.send_message(message.chat.id, "<b>Welcome!</b> Choose a product to pay via UPI (auto-verified):", reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("buy:"))
def handle_buy(call):
    key = call.data.split(":", 1)[1]
    product = PRODUCTS.get(key)
    if not product:
        return
    order_id = f"ORD{call.from_user.id}{int(time.time())}"
    with db_lock:
        db.execute(
            "INSERT INTO orders (order_id, user_id, product_key, amount) VALUES (?, ?, ?, ?)",
            (order_id, call.from_user.id, key, product["price"]),
        )
        db.commit()
    pay_url = build_pay_link(product["price"], order_id)
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton(f"Pay ₹{product['price']} via UPI", url=pay_url))
    bot.send_message(
        call.message.chat.id,
        f"🧾 <b>Order:</b> <code>{order_id}</code>\n💰 <b>Amount:</b> ₹{product['price']}\n\nTap below to pay. Delivery is automatic once verified.",
        reply_markup=kb,
    )
    threading.Thread(target=poll_in_background, args=(order_id, call.message.chat.id), daemon=True).start()
    bot.answer_callback_query(call.id)


if __name__ == "__main__":
    print("Telegram UPI Shop Bot running...")
    bot.infinity_polling(skip_pending=True)
