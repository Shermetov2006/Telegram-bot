import asyncio
from datetime import datetime, timedelta, timezone
import json
import logging
import os
from pathlib import Path
from typing import Any

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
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

# Admin Telegram ID (Render Environment Variables ga ADMIN_ID qo'shing)
# Agar kiritilmasa, bot adminga xabar yubormaydi va tugmani ko'rsatmaydi.
ADMIN_ID_RAW = os.getenv("ADMIN_ID", "5432806576").strip()
ADMIN_ID = int(ADMIN_ID_RAW) if ADMIN_ID_RAW.isdigit() else 0
ADMIN_USERNAME = "shermetov_cs"

# Toshkent vaqti (UTC+5)
TASHKENT_TZ = timezone(timedelta(hours=5))

DATA_FILE = Path("users.json")


def now_tashkent_str() -> str:
  return datetime.now(TASHKENT_TZ).strftime("%Y-%m-%d %H:%M")


def load_users() -> dict[int, dict[str, Any]]:
  if not DATA_FILE.exists():
    return {}
  try:
    raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {int(k): v for k, v in raw.items()}
  except Exception as e:
    logger.warning("users.json o‘qishda xatolik: %s", e)
    return {}


def save_users(users: dict[int, dict[str, Any]]) -> None:
  try:
    DATA_FILE.write_text(
        json.dumps(users, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
  except Exception as e:
    logger.warning("users.json saqlashda xatolik: %s", e)


USERS_DB: dict[int, dict[str, Any]] = load_users()


class RegistrationStates(StatesGroup):
  waiting_full_name = State()


dp = Dispatcher(storage=MemoryStorage())


def is_admin(user_id: int) -> bool:
  return ADMIN_ID != 0 and user_id == ADMIN_ID


def build_main_keyboard(user_id: int) -> InlineKeyboardMarkup:
  buttons = [
      [
          InlineKeyboardButton(
              text="Testni boshlash (Mindset)",
              web_app=WebAppInfo(url=WEBAPP_URL),
          )
      ],
      [
          InlineKeyboardButton(
              text="Adminga bog‘lanish",
              callback_data="contact_admin",
          )
      ],
  ]
  if is_admin(user_id):
    buttons.append([
        InlineKeyboardButton(
            text="Foydalanuvchilar",
            callback_data="admin_users",
        )
    ])
  return InlineKeyboardMarkup(inline_keyboard=buttons)


def build_contact_admin_keyboard() -> InlineKeyboardMarkup:
  return InlineKeyboardMarkup(
      inline_keyboard=[[
          InlineKeyboardButton(
              text="Admin",
              url=f"https://t.me/{ADMIN_USERNAME}",
          )
      ]]
  )


@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
  if not message.from_user:
    return

  await state.clear()
  user_id = message.from_user.id
  existing = USERS_DB.get(user_id)

  if existing and existing.get("full_name"):
    if not WEBAPP_URL.startswith("https://"):
      await message.answer(
          "WEBAPP_URL HTTPS manzilga sozlanmagan.",
          reply_markup=ReplyKeyboardRemove(),
      )
      return

    await message.answer(
        f"Xush kelibsiz, {existing['full_name']}!\n"
        "Ismni o‘zgartirish uchun /edit_name buyrug‘idan foydalaning.",
        reply_markup=build_main_keyboard(user_id),
    )
    return

  await state.set_state(RegistrationStates.waiting_full_name)
  await message.answer(
      "Mindset platformasiga xush kelibsiz!\n\n"
      "Reyting (scoreboard) uchun **ism va familiyangizni** kiriting.\n"
      "Masalan: `Ali Valiyev`",
      parse_mode="Markdown",
      reply_markup=ReplyKeyboardRemove(),
  )


@dp.message(Command("edit_name"))
async def cmd_edit_name(message: Message, state: FSMContext) -> None:
  if not message.from_user:
    return

  await state.set_state(RegistrationStates.waiting_full_name)
  await message.answer(
      "Yangi **ism va familiyangizni** kiriting.\nMasalan: `Ali Valiyev`",
      parse_mode="Markdown",
      reply_markup=ReplyKeyboardRemove(),
  )


@dp.message(RegistrationStates.waiting_full_name, F.text)
async def process_full_name(message: Message, state: FSMContext, bot: Bot) -> None:
  if not message.from_user or not message.text:
    return

  full_name = " ".join(message.text.strip().split())
  if full_name.startswith("/"):
    await message.answer(
        "Iltimos, buyruq emas, ism va familiyangizni yozing (masalan: `Ali"
        " Valiyev`).",
        parse_mode="Markdown",
    )
    return

  if len(full_name) < 3 or len(full_name.split()) < 2:
    await message.answer(
        "Iltimos, ism va familiyani to‘liq kiriting (masalan: `Ali Valiyev`).",
        parse_mode="Markdown",
    )
    return

  user_id = message.from_user.id
  is_update = user_id in USERS_DB
  joined_at = (
      USERS_DB[user_id].get("joined_at", now_tashkent_str())
      if is_update
      else now_tashkent_str()
  )

  USERS_DB[user_id] = {
      "user_id": user_id,
      "username": message.from_user.username,
      "full_name": full_name,
      "joined_at": joined_at,
  }
  save_users(USERS_DB)
  await state.clear()

  # Yangi foydalanuvchi qo'shilganda adminga xabar yuborish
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

  if not WEBAPP_URL.startswith("https://"):
    await message.answer(
        "WEBAPP_URL HTTPS manzilga sozlanmagan.",
        reply_markup=ReplyKeyboardRemove(),
    )
    return

  prefix = "Ismingiz yangilandi" if is_update else "Tayyor"
  await message.answer(
      f"{prefix}, {full_name}! Endi testni boshlashingiz mumkin:",
      reply_markup=build_main_keyboard(user_id),
  )


@dp.callback_query(F.data == "contact_admin")
async def cb_contact_admin(callback: CallbackQuery) -> None:
  text = (
      "Fikr va takliflaringiz biz uchun muhim!\n\n"
      "• Botda yana qanday o‘zgarishlar bo‘lishini xohlaysiz?\n"
      "• Qanday qiziqarli, fikrlashni oshiradigan savollar qo‘shilishini xohlaysiz?\n\n"
      "Quyidagi tugma orqali to‘g‘ridan-to‘g‘ri adminga yozishingiz mumkin:"
  )
  if callback.message:
    await callback.message.answer(
        text,
        reply_markup=build_contact_admin_keyboard(),
    )
  await callback.answer()


@dp.callback_query(F.data == "admin_users")
async def cb_admin_users(callback: CallbackQuery) -> None:
  if not callback.from_user or not is_admin(callback.from_user.id):
    await callback.answer("Bu bo‘lim faqat admin uchun.", show_alert=True)
    return

  if not USERS_DB:
    if callback.message:
      await callback.message.answer("Hozircha ro‘yxatdan o‘tganlar yo‘q.")
    await callback.answer()
    return

  lines = [f"Foydalanuvchilar ro‘yxati ({len(USERS_DB)} ta):\n"]
  for idx, u in enumerate(USERS_DB.values(), start=1):
    name = u.get("full_name", "Noma'lum")
    joined = u.get("joined_at", "Noma'lum")
    uname = f"@{u['username']}" if u.get("username") else "username yo‘q"
    lines.append(f"{idx}. {name} ({uname}) — {joined}")

  # Telegram 4096 belgilik cheklovi uchun bo'lib yuborish
  chunk = ""
  for line in lines:
    if len(chunk) + len(line) + 1 > 3900:
      if callback.message:
        await callback.message.answer(chunk)
      chunk = line + "\n"
    else:
      chunk += line + "\n"

  if chunk and callback.message:
    await callback.message.answer(chunk)

  await callback.answer()


@dp.message(F.web_app_data)
async def handle_webapp_data(message: Message) -> None:
  if not message.from_user:
    return

  raw = message.web_app_data.data
  user = USERS_DB.get(message.from_user.id, {})
  full_name = (
      user.get("full_name") or message.from_user.full_name or "Foydalanuvchi"
  )

  try:
    payload = json.loads(raw)
    score = payload.get("score", "N/A")
    level = payload.get("level", "Umumiy")
    text = (
        "Sertifikat (Demo)\n"
        f"Foydalanuvchi: {full_name}\n"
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