import asyncio

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from models.user import User

CHANNEL_USERNAME = "@datakratone"
CHECK_INTERVAL = 30  # секунд


async def check_all_subscriptions(bot: Bot):
    users = await User.get_all()
    for user in users:
        user_id = user.user_id
        try:
            member = await bot.get_chat_member(
                chat_id=CHANNEL_USERNAME, user_id=user_id
            )
            is_subscribed = member.status in ["member", "administrator", "creator"]
            if is_subscribed:
                await User.update(user_id=user_id, discount_chanel=5)

            else:
                await User.update(user_id=user_id, discount_chanel=0)

        except TelegramBadRequest:
            print(f"⚠️ TelegramBadRequest при проверке {user_id}")
        await asyncio.sleep(0.1)  # небольшая задержка, чтобы не превышать лимиты


def setup_scheduler(bot: Bot):
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        check_all_subscriptions,
        trigger=IntervalTrigger(seconds=CHECK_INTERVAL),
        kwargs={"bot": bot},
    )
    scheduler.start()
    print("🕓 Постоянная проверка подписки запущена")
