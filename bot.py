# import asyncio
# import json
# import os
# from aiogram import Bot, Dispatcher, F
# from aiogram.filters import CommandStart
# from aiogram.types import (
#     InlineKeyboardButton,
#     InlineKeyboardMarkup,
#     Message,
#     WebAppInfo,
# )
# from dotenv import load_dotenv

# load_dotenv()

# BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
# WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip()

# dp = Dispatcher()


# @dp.message(CommandStart())
# async def cmd_start(message: Message) -> None:
#     if not WEBAPP_URL.startswith("https://"):
#         await message.answer(
#             "WEBAPP_URL HTTPS manzilga sozlanmagan. .env faylini tekshiring."
#         )
#         return

#     keyboard = InlineKeyboardMarkup(
#         inline_keyboard=[
#             [
#                 InlineKeyboardButton(
#                     text="Testni boshlash (Mindset)",
#                     web_app=WebAppInfo(url=WEBAPP_URL),
#                 )
#             ]
#         ]
#     )
#     await message.answer(
#         "Mindset platformasiga xush kelibsiz! Mantiqiy testni boshlash uchun tugmani bosing.",
#         reply_markup=keyboard,
#     )


# @dp.message(F.web_app_data)
# async def handle_webapp_data(message: Message) -> None:
#     raw = message.web_app_data.data
#     try:
#         payload = json.loads(raw)
#         score = payload.get("score", "N/A")
#         level = payload.get("level", "Umumiy")
#         text = (
#             "Sertifikat (Demo)\n"
#             f"Foydalanuvchi: {message.from_user.full_name}\n"
#             f"Bosqich: {level}\n"
#             f"Natija: {score}"
#         )
#     except Exception:
#         text = f"WebApp natijasi qabul qilindi: {raw}"

#     await message.answer(text)


# async def main() -> None:
#     if not BOT_TOKEN:
#         raise RuntimeError("BOT_TOKEN .env faylida topilmadi.")
#     bot = Bot(token=BOT_TOKEN)
#     await dp.start_polling(bot)


# if __name__ == "__main__":
#     asyncio.run(main())

#new code 
import asyncio
import json
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip()
PORT = int(os.getenv("PORT", "10000"))

dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    if not WEBAPP_URL.startswith("https://"):
        await message.answer(
            "WEBAPP_URL HTTPS manzilga sozlanmagan. Environment Variables ni tekshiring."
        )
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Testni boshlash (Mindset)",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ]
        ]
    )
    await message.answer(
        "Mindset platformasiga xush kelibsiz! Mantiqiy testni boshlash uchun tugmani bosing.",
        reply_markup=keyboard,
    )


@dp.message(F.web_app_data)
async def handle_webapp_data(message: Message) -> None:
    raw = message.web_app_data.data
    try:
        payload = json.loads(raw)
        score = payload.get("score", "N/A")
        level = payload.get("level", "Umumiy")
        full_name = message.from_user.full_name if message.from_user else "Foydalanuvchi"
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
