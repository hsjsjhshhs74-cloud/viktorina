import asyncio
import logging
import os
from aiogram import Bot, Dispatcher
from dotenv import load_dotenv

from handlers import router


load_dotenv()

async def main():
    logging.basicConfig(level=logging.INFO)
    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token:
        raise ValueError("Токен не найден! Проверьте файл .env")
        
    bot = Bot(token=bot_token)
    dp = Dispatcher()
    
    dp.include_router(router)
    
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

