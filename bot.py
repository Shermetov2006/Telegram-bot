import asyncio
import json
import logging
import os
import re
from typing import Any

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    WebAppInfo,
)
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
WEBAPP_URL = (
    os.getenv("WEBAPP_URL") or "https://shermetov2006.github.io/Telegram-bot/"
).strip()
PORT = int(os.getenv("PORT", "10000"))

# Vaqtinchalik xotira (keyinchalik PostgreSQL / Supabase / API ga ko'chiriladi)
USERS_DB: dict[int, dict[str, Any]] = {}


class RegistrationStates(StatesGroup):
    waiting_full_name = State()
    waiting_phone = State()


dp = Dispatcher(storage=MemoryStorage())


def build_phone_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="Telefon raqamni yuborish",
                    request_contact=True,
                )
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def build_webapp_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Testni boshlash (Mindset)",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ]
        ]
    )


def normalize_phone(raw_phone: str) -> str:
    digits = re.sub(r"[^\d+]", "", raw_phone)
    if digits and not digits.startswith("+"):
        digits = f"+{digits}"
    return digits


@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return

    user_id = message.from_user.id
    existing = USERS_DB.get(user_id)

    if existing and existing.get("full_name") and existing.get("phone"):
        if not WEBAPP_URL.startswith("https://"):
            await message.answer(
                "WEBAPP_URL HTTPS manzilga sozlanmagan.",
                reply_markup=ReplyKeyboardRemove(),
            )
            return

        await message.answer(
            f"Qaytganingiz bilan, {existing['full_name']}! Testni boshlash uchun tugmani bosing.",
            reply_markup=ReplyKeyboardRemove(),
        )
        await message.answer(
            "Mindset platformasi tayyor:",
            reply_markup=build_webapp_keyboard(),
        )
        return

    await state.set_state(RegistrationStates.waiting_full_name)
    await message.answer(
        "Mindset platformasiga xush kelibsiz!\n\n"
        "Reyting (scoreboard) uchun avval **ism va familiyangizni** kiriting.\n"
        "Masalan: `Ali Valiyev`",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(RegistrationStates.waiting_full_name, F.text)
async def process_full_name(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.text:
        return

    full_name = " ".join(message.text.strip().split())
    if len(full_name) < 3 or len(full_name.split()) < 2:
        await message.answer(
            "Iltimos, ism va familiyani to‘liq kiriting (masalan: `Ali Valiyev`).",
            parse_mode="Markdown",
        )
        return

    await state.update_data(full_name=full_name)
    await state.set_state(RegistrationStates.waiting_phone)

    await message.answer(
        f"Rahmat, {full_name}.\n\n"
        "Endi pastdagi tugma orqali **Telegram telefon raqamingizni** yuboring.",
        parse_mode="Markdown",
        reply_markup=build_phone_keyboard(),
    )


@dp.message(RegistrationStates.waiting_phone, F.contact)
async def process_contact(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.contact:
        return

    contact = message.contact
    if contact.user_id and contact.user_id != message.from_user.id:
        await message.answer(
            "Iltimos, boshqaning raqamini emas, o‘zingizning Telegram raqamingizni yuboring.",
            reply_markup=build_phone_keyboard(),
        )
        return

    data = await state.get_data()
    full_name = data.get("full_name") or (message.from_user.full_name or "Foydalanuvchi")
    phone = normalize_phone(contact.phone_number)

    USERS_DB[message.from_user.id] = {
        "user_id": message.from_user.id,
        "username": message.from_user.username,
        "full_name": full_name,
        "phone": phone,
    }
    await state.clear()

    await message.answer(
        "Ro‘yxatdan o‘tish yakunlandi!",
        reply_markup=ReplyKeyboardRemove(),
    )

    if not WEBAPP_URL.startswith("https://"):
        await message.answer("WEBAPP_URL HTTPS manzilga sozlanmagan.")
        return

    await message.answer(
        f"Ishtirokchi: {full_name}\nTelefon: {phone}\n\nEndi testni boshlashingiz mumkin:",
        reply_markup=build_webapp_keyboard(),
    )


@dp.message(RegistrationStates.waiting_phone)
async def process_phone_invalid(message: Message) -> None:
    await message.answer(
        "Telefon raqamni qo‘lda yozmang — pastdagi **Telefon raqamni yuborish** tugmasini bosing.",
        parse_mode="Markdown",
        reply_markup=build_phone_keyboard(),
    )


@dp.message(F.web_app_data)
async def handle_webapp_data(message: Message) -> None:
    if not message.from_user:
        return

    raw = message.web_app_data.data
    user = USERS_DB.get(message.from_user.id, {})
    full_name = user.get("full_name") or message.from_user.full_name or "Foydalanuvchi"
    phone = user.get("phone", "Ko‘rsatilmagan")

    try:
        payload = json.loads(raw)
        score = payload.get("score", "N/A")
        level = payload.get("level", "Umumiy")
        text = (
            "Sertifikat (Demo)\n"
            f"Foydalanuvchi: {full_name}\n"
            f"Telefon: {phone}\n"
            f"Bosqich: {level}\n"
            f"Natija: {score}"
        )
    except Exception:
        text = f"WebApp natijasi qabul qilindi: {raw}"

    await message.answer(text)


async def health_handler(request: web.Request) -> web.Response:
    return web.Response(text="OK", status=200)


async def start_web_server() -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)

    runner = web.AppRunner(app)
    await runner.setup()

    site = web.TCPSite(runner, host="0.0.0.0", port=PORT)
    await site.start()
    logger.info("HTTP health server running on 0.0.0.0:%s", PORT)
    return runner


async def run_bot(bot: Bot) -> None:
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable topilmadi.")

    bot = Bot(token=BOT_TOKEN)
    runner = await start_web_server()

    try:
        await run_bot(bot)
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
