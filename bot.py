import hmac
import hashlib
from urllib.parse import parse_qsl
import asyncio
from datetime import datetime, timedelta, timezone
import json
import logging
import os
import random
from typing import Any

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    WebAppInfo,
)
from aiohttp import web
import asyncpg
from dotenv import load_dotenv

import db

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
WEBAPP_URL = (
    os.getenv("WEBAPP_URL") or "https://shermetov2006.github.io/Telegram-bot/"
).strip()
PORT = int(os.getenv("PORT", "10000"))

ADMIN_ID_RAW = os.getenv("ADMIN_ID", "0").strip()
ADMIN_ID = int(ADMIN_ID_RAW) if ADMIN_ID_RAW.isdigit() else 0
ADMIN_USERNAME = "shermetov_cs"

TASHKENT_TZ = timezone(timedelta(hours=5))

BTN_START_TEST = "🧠 Testni boshlash"
BTN_CONTACT_ADMIN = "📩 Adminga bog‘lanish"
BTN_EDIT_NAME = "✏️ Ismni o‘zgartirish"
BTN_USERS = "👥 Foydalanuvchilar"

MORNING_QUOTES = [
    "Xayrli tong, {name}! ☀️ O‘z ustingizda ishlashni unutmang — bugun ham 1% kuchliroq bo‘ling.",
    "Tonggi eslatma: katta natijalar har kungi kichik mantiqiy mashqlardan boshlanadi. Bugun bitta test ishlang!",
    "Yangi kun, yangi imkoniyat. Diqqatni jamlang va fikrlash tezligingizni sinab ko‘ring.",
    "O‘z ustingizda ishlashni unutmang! Bugungi rejangizga kamida 5 daqiqa Mindset’ni qo‘shing.",
]

EVENING_QUOTES = [
    "Kechki eslatma 🌙: bugun o‘z ustingizda ishlashni unutmadingizmi? Kunni bitta mantiqiy test bilan yakunlang.",
    "Kechki xulosa: kechagi sizdan kuchliroq bo‘lish — eng yaxshi g‘alaba. Natijangizni tekshirib ko‘ring!",
    "Kun yakunida miyani to‘liq o‘chirmang — qisqa tahlil ertangi kuningizni yengillashtiradi.",
    "O‘z ustingizda ishlashni unutmang! Ertaga ham shu tempda davom eting.",
]

DB_POOL: asyncpg.Pool | None = None


def now_tashkent() -> datetime:
    return datetime.now(TASHKENT_TZ)


def now_tashkent_str() -> str:
    return now_tashkent().strftime("%Y-%m-%d %H:%M")


def require_pool() -> asyncpg.Pool:
    if DB_POOL is None:
        raise RuntimeError("DB_POOL ishga tushmagan.")
    return DB_POOL


class RegistrationStates(StatesGroup):
    waiting_full_name = State()


dp = Dispatcher(storage=MemoryStorage())


def is_admin(user_id: int) -> bool:
    return ADMIN_ID != 0 and user_id == ADMIN_ID


def build_reply_menu(user_id: int) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text=BTN_START_TEST)],
        [
            KeyboardButton(text=BTN_CONTACT_ADMIN),
            KeyboardButton(text=BTN_EDIT_NAME),
        ],
    ]
    if is_admin(user_id):
        rows.append([KeyboardButton(text=BTN_USERS)])

    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
    )


def build_webapp_inline_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text="Testni boshlash (Mindset)",
                web_app=WebAppInfo(url=WEBAPP_URL),
            )
        ]]
    )


def build_contact_admin_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text="Admin",
                url=f"https://t.me/{ADMIN_USERNAME}",
            )
        ]]
    )


async def send_users_list(target: Message) -> None:
    users = await db.list_users(require_pool())
    if not users:
        await target.answer("Hozircha ro‘yxatdan o‘tganlar yo‘q.")
        return

    lines = [f"Foydalanuvchilar ro‘yxati ({len(users)} ta):\n"]
    for idx, u in enumerate(users, start=1):
        name = u.get("full_name", "Noma'lum")
        joined = u.get("joined_at", "Noma'lum")
        uname = f"@{u['username']}" if u.get("username") else "username yo‘q"
        rem = "🔔" if u.get("reminders_enabled", True) else "🔕"
        lines.append(f"{idx}. {rem} {name} ({uname}) — {joined}")

    chunk = ""
    for line in lines:
        if len(chunk) + len(line) + 1 > 3900:
            await target.answer(chunk)
            chunk = line + "\n"
        else:
            chunk += line + "\n"

    if chunk:
        await target.answer(chunk)


@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return

    await state.clear()
    user_id = message.from_user.id
    existing = await db.get_user(require_pool(), user_id)

    if existing and existing.get("full_name"):
        await message.answer(
            f"Xush kelibsiz, {existing['full_name']}!\n"
            "Pastdagi menyudan foydalaning.",
            reply_markup=build_reply_menu(user_id),
        )
        return

    await state.set_state(RegistrationStates.waiting_full_name)
    await message.answer(
        "Mindset platformasiga xush kelibsiz!\n\n"
        "Reyting (scoreboard) uchun **ism va familiyangizni** kiriting.\n"
        "Masalan: `Ali Valiyev`",
        parse_mode="Markdown",
    )


@dp.message(Command("reminders"))
async def cmd_reminders(message: Message) -> None:
    if not message.from_user:
        return

    user_id = message.from_user.id
    user = await db.get_user(require_pool(), user_id)
    if not user:
        await message.answer("Avval /start orqali ism-familiyangizni kiriting.")
        return

    new_state = not bool(user.get("reminders_enabled", True))
    await db.set_reminders_enabled(require_pool(), user_id, new_state)

    status_text = (
        "yoqildi (har kuni 08:00 va 20:00 da eslatma keladi)"
        if new_state
        else "o‘chirildi"
    )
    await message.answer(f"Kunlik eslatmalar {status_text}.")


@dp.message(Command("top"))
async def cmd_top(message: Message) -> None:
    rows = await db.get_top_scores(require_pool(), limit=10)
    if not rows:
        await message.answer("Hozircha reytingda natijalar yo‘q.")
        return

    lines = ["🏆 Top 10 natijalar:\n"]
    for idx, row in enumerate(rows, start=1):
        lines.append(f"{idx}. {row['full_name']} — {row['best_score']} ({row['level']})")
    await message.answer("\n".join(lines))


@dp.message(Command("edit_name"))
@dp.message(F.text == BTN_EDIT_NAME)
async def cmd_edit_name(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return

    await state.set_state(RegistrationStates.waiting_full_name)
    await message.answer(
        "Yangi **ism va familiyangizni** kiriting.\nMasalan: `Ali Valiyev`",
        parse_mode="Markdown",
    )


@dp.message(F.text == BTN_START_TEST)
async def handle_start_test_button(message: Message) -> None:
    if not message.from_user:
        return

    if not WEBAPP_URL.startswith("https://"):
        await message.answer("WEBAPP_URL HTTPS manzilga sozlanmagan.")
        return

    await message.answer(
        "Mindset testini ochish uchun tugmani bosing:",
        reply_markup=build_webapp_inline_keyboard(),
    )


@dp.message(F.text == BTN_CONTACT_ADMIN)
async def handle_contact_admin_button(message: Message) -> None:
    text = (
        "Fikr va takliflaringiz biz uchun muhim!\n\n"
        "• Botda yana qanday o‘zgarishlar bo‘lishini xohlaysiz?\n"
        "• Qanday qiziqarli, fikrlashni oshiradigan savollar qo‘shilishini xohlaysiz?\n\n"
        "Quyidagi tugma orqali to‘g‘ridan-to‘g‘ri adminga yozishingiz mumkin:"
    )
    await message.answer(text, reply_markup=build_contact_admin_keyboard())


@dp.message(F.text == BTN_USERS)
async def handle_users_button(message: Message) -> None:
    if not message.from_user or not is_admin(message.from_user.id):
        await message.answer("Bu bo‘lim faqat admin uchun.")
        return

    await send_users_list(message)


@dp.message(RegistrationStates.waiting_full_name, F.text)
async def process_full_name(
    message: Message, state: FSMContext, bot: Bot
) -> None:
    if not message.from_user or not message.text:
        return

    full_name = " ".join(message.text.strip().split())
    if full_name.startswith("/"):
        await message.answer(
            "Iltimos, buyruq emas, ism va familiyangizni yozing (masalan: `Ali Valiyev`).",
            parse_mode="Markdown",
        )
        return

    if len(full_name) < 3 or len(full_name.split()) < 2:
        await message.answer(
            "Iltimos, ism va familiyani to‘liq kiriting (masalan: `Ali Valiyev`).",
            parse_mode="Markdown",
        )
        return

    pool = require_pool()
    user_id = message.from_user.id
    existing = await db.get_user(pool, user_id)
    is_update = existing is not None
    joined_at = (
        existing.get("joined_at", now_tashkent_str())
        if existing
        else now_tashkent_str()
    )
    reminders_enabled = (
        bool(existing.get("reminders_enabled", True)) if existing else True
    )

    await db.upsert_user(
        pool=pool,
        user_id=user_id,
        username=message.from_user.username,
        full_name=full_name,
        joined_at=joined_at,
        reminders_enabled=reminders_enabled,
    )
    await state.clear()

    if not is_update and ADMIN_ID != 0 and user_id != ADMIN_ID:
        username_text = (
            f"@{message.from_user.username}"
            if message.from_user.username
            else "yo‘q"
        )
        admin_msg = (
            "Yangi foydalanuvchi qo‘shildi!\n\n"
            f"Ism-familiya: {full_name}\n"
            f"Username: {username_text}\n"
            f"ID: `{user_id}`\n"
            f"Qo‘shilgan vaqt: {joined_at}"
        )
        try:
            await bot.send_message(
                chat_id=ADMIN_ID, text=admin_msg, parse_mode="Markdown"
            )
        except Exception as e:
            logger.warning("Adminga xabar yuborib bo‘lmadi: %s", e)

    prefix = "Ismingiz yangilandi" if is_update else "Tayyor"
    await message.answer(
        f"{prefix}, {full_name}! Pastdagi menyudan testni boshlashingiz mumkin:",
        reply_markup=build_reply_menu(user_id),
    )


@dp.message(F.web_app_data)
async def handle_webapp_data(message: Message, bot: Bot) -> None:
    if not message.from_user:
        return

    pool = require_pool()
    raw = message.web_app_data.data
    user = await db.get_user(pool, message.from_user.id)

    db_name = (
        (user.get("full_name") if user else None)
        or message.from_user.full_name
        or "Foydalanuvchi"
    )

    try:
        payload = json.loads(raw)

        name = str(payload.get("name") or db_name).strip()
        age_group = str(
            payload.get("ageGroup") or payload.get("age_group") or "-"
        ).strip()
        topic = str(
            payload.get("topic") or payload.get("level") or "Umumiy"
        ).strip()

        score_raw = payload.get("score")
        total_raw = payload.get("total")

        if isinstance(score_raw, (int, float)) and not isinstance(score_raw, bool):
            score_int = int(score_raw)
            if user:
                await db.add_score(pool, message.from_user.id, topic, score_int)

            if (
                isinstance(total_raw, (int, float))
                and not isinstance(total_raw, bool)
                and int(total_raw) > 0
            ):
                score_part = f"{score_int}/{int(total_raw)} dan"
            else:
                score_part = f"{score_int} ball"

            formatted = f"{name} > {age_group} > {topic} > {score_part}"

            await message.answer(formatted)

            if ADMIN_ID != 0 and message.from_user.id != ADMIN_ID:
                try:
                    await bot.send_message(chat_id=ADMIN_ID, text=formatted)
                except Exception as e:
                    logger.warning("Adminga natija yuborilmadi: %s", e)
            return
    except Exception:
        pass

    await message.answer(f"WebApp natijasi qabul qilindi: {raw}")


async def broadcast_reminder(bot: Bot, period: str) -> None:
    quotes = MORNING_QUOTES if period == "morning" else EVENING_QUOTES
    kb = (
        build_webapp_inline_keyboard()
        if WEBAPP_URL.startswith("https://")
        else None
    )

    users = await db.list_users(require_pool())
    sent_count = 0
    for user in users:
        if not user.get("reminders_enabled", True):
            continue

        user_id = int(user["user_id"])
        name = user.get("full_name") or "do‘st"
        quote = random.choice(quotes).format(name=name)
        try:
            await bot.send_message(chat_id=user_id, text=quote, reply_markup=kb)
            sent_count += 1
            await asyncio.sleep(0.05)
        except Exception as e:
            logger.warning("Eslatma yuborilmadi (%s): %s", user_id, e)

    logger.info("Eslatma (%s) yuborildi: %s ta foydalanuvchi", period, sent_count)


async def reminder_loop(bot: Bot) -> None:
    slots = {
        (8, 0): "morning",
        (20, 0): "evening",
    }
    while True:
        try:
            now = now_tashkent()
            period = slots.get((now.hour, now.minute))
            if period:
                slot_key = f"{now.strftime('%Y-%m-%d')}_{period}"
                last_slot = await db.get_last_reminder_slot(require_pool())
                if last_slot != slot_key:
                    await broadcast_reminder(bot, period)
                    await db.set_last_reminder_slot(require_pool(), slot_key)
        except Exception as e:
            logger.warning("reminder_loop xatosi: %s", e)
        await asyncio.sleep(20)

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
}


def verify_init_data(init_data: str, bot_token: str) -> dict | None:
    data = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = data.pop("hash", None)
    if not received_hash:
        return None
    check_string = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    calc_hash = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc_hash, received_hash):
        return None
    return json.loads(data.get("user", "{}"))


async def handle_result(request: web.Request) -> web.Response:
    bot: Bot = request.app["bot"]

    try:
        body = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "bad json"}, status=400, headers=CORS_HEADERS)

    tg_user = verify_init_data(str(body.get("initData", "")), BOT_TOKEN)
    if not tg_user or "id" not in tg_user:
        return web.json_response({"ok": False, "error": "unauthorized"}, status=403, headers=CORS_HEADERS)

    try:
        level = str(body["level"]).strip()
        topic = str(body["topic"]).strip()
        score = int(body["score"])
        total = int(body["total"])
    except (KeyError, ValueError, TypeError):
        return web.json_response({"ok": False, "error": "bad data"}, status=400, headers=CORS_HEADERS)

    if total <= 0:
        return web.json_response({"ok": False, "error": "bad total"}, status=400, headers=CORS_HEADERS)

    user_id = int(tg_user["id"])
    pool = require_pool()
    user = await db.get_user(pool, user_id)

    # Ism: ro'yxatdan o'tgan ism-familiya, bo'lmasa testdan kelgan ism
    name = (
        (user.get("full_name") if user else None)
        or str(body.get("name") or tg_user.get("first_name") or "Foydalanuvchi")
    ).strip()

    if user:
        await db.add_score(pool, user_id, topic, score)

    text = f"{name} > {level} > {topic} > {score}/{total}"
    await bot.send_message(chat_id=user_id, text=text)

    if ADMIN_ID != 0 and user_id != ADMIN_ID:
        try:
            await bot.send_message(chat_id=ADMIN_ID, text=text)
        except Exception as e:
            logger.warning("Adminga natija yuborilmadi: %s", e)

    return web.json_response({"ok": True}, headers=CORS_HEADERS)


async def handle_options(request: web.Request) -> web.Response:
    return web.Response(status=204, headers=CORS_HEADERS)
async def health_handler(request: web.Request) -> web.Response:
    return web.Response(text="OK", status=200)


async def start_web_server(bot: Bot) -> web.AppRunner:
    app = web.Application()
    app["bot"] = bot
    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)
    app.router.add_post("/api/result", handle_result)
    app.router.add_options("/api/result", handle_options)

    runner = web.AppRunner(app)
    await runner.setup()

    site = web.TCPSite(runner, host="0.0.0.0", port=PORT)
    await site.start()
    logger.info("HTTP server running on 0.0.0.0:%s", PORT)
    return runner


async def run_bot(bot: Bot) -> None:
    reminder_task = asyncio.create_task(reminder_loop(bot))
    try:
        await dp.start_polling(bot)
    finally:
        reminder_task.cancel()
        await asyncio.gather(reminder_task, return_exceptions=True)
        await bot.session.close()


async def main() -> None:
    global DB_POOL
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable topilmadi.")

    DB_POOL = await db.create_db_pool()
    bot = Bot(token=BOT_TOKEN)
    runner = await start_web_server(bot)

    try:
        await run_bot(bot)
    finally:
        await runner.cleanup()
        if DB_POOL is not None:
            await DB_POOL.close()


if __name__ == "__main__":
    asyncio.run(main())