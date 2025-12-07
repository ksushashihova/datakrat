from bot.handler import r as basic_router
from bot.keyboards.keyboard import r as keyboard_router
from bot.admin import r as admin_router
from bot.middlewares.album_middleware import AlbumMiddleware
from bot.support import r as support_router
from bot.promo import r as promo_router
import asyncio

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage

from bot.sheduler import setup_scheduler
from settings.config import settings



async def bot_startup():
    bot = Bot(
        token=settings.TG_API,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


    storage = RedisStorage.from_url(f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}")
    dp = Dispatcher(storage=storage)

    dp.include_routers(basic_router,keyboard_router,admin_router,support_router,promo_router)
    setup_scheduler(bot)
    
    dp.message.middleware.register(AlbumMiddleware())
    
    await bot.delete_webhook(drop_pending_updates=True)

    print("Bot start")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(bot_startup())
