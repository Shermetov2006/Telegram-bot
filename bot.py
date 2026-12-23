import asyncio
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

DATA_FILE = Path("users.json")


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


def build_webapp_keyboard() -> InlineKeyboardMarkup:
  return InlineKeyboardMarkup(
      inline_keyboard=[[
          InlineKeyboardButton(
              text="Testni boshlash (Mindset)",
              web_app=WebAppInfo(url=WEBAPP_URL),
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
        reply_markup=build_webapp_keyboard(),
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
async def process_full_name(message: Message, state: FSMContext) -> None:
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

  is_update = message.from_user.id in USERS_DB

  USERS_DB[message.from_user.id] = {
      "user_id": message.from_user.id,
      "username": message.from_user.username,
      "full_name": full_name,
  }
  save_users(USERS_DB)
  await state.clear()

  if not WEBAPP_URL.startswith("https://"):
    await message.answer(
        "WEBAPP_URL HTTPS manzilga sozlanmagan.",
        reply_markup=ReplyKeyboardRemove(),
    )
    return

  prefix = "Ismingiz yangilandi" if is_update else "Tayyor"
  await message.answer(
      f"{prefix}, {full_name}! Endi testni boshlashingiz mumkin:",
      reply_markup=build_webapp_keyboard(),
  )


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