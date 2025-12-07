import json

from aiogram import Bot, F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from bot.admin import ADMIN_IDS
from settings.config import settings

r = Router()


class PromoState(StatesGroup):
    waiting_for_promo = State()


redis = RedisStorage.from_url(
    f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}"
).redis


@r.message(F.text == "Добавить акцию")
async def start_set_promo(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(PromoState.waiting_for_promo)
    await message.answer(
        "✍️ Пришли текст акции (можно с одним фото и подписью).\n"
        "Если действие больше не актуально, то нажми Отмена в меню."
    )


@r.message(PromoState.waiting_for_promo)
async def save_promo(message: Message, state: FSMContext):
    promo = {
        "text": message.caption or message.text,
        "photo": message.photo[-1].file_id if message.photo else None,
    }
    await redis.rpush("promo:list", json.dumps(promo))
    await state.clear()
    await message.answer(
        "✅ Акция добавлена в список. Пользователи могут её просматривать."
    )


@r.message(F.text == "Показать все акции")
async def show_promos_for_admin(message: Message, bot: Bot):
    if message.from_user.id not in ADMIN_IDS:
        return

    promos = await redis.lrange("promo:list", 0, -1)
    if not promos:
        await message.answer("❗ В Redis нет сохранённых акций.")
        return

    for index, raw in enumerate(promos):
        promo = json.loads(raw)
        markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🗑 Удалить", callback_data=f"del_promo_{index}"
                    )
                ]
            ]
        )
        if promo.get("photo"):
            await bot.send_photo(
                chat_id=message.chat.id,
                photo=promo["photo"],
                caption=promo["text"],
                reply_markup=markup,
            )
        else:
            await message.answer(promo["text"], reply_markup=markup)


@r.callback_query(F.data.startswith("del_promo_"))
async def delete_specific_promo(callback: CallbackQuery):
    index = int(callback.data.split("_")[-1])
    await redis.lset("promo:list", index, "__DELETED__")
    await redis.lrem("promo:list", 1, "__DELETED__")

    try:
        await callback.message.delete()  # Просто удаляем сообщение
    except Exception as e:
        print(f"Ошибка при удалении сообщения: {e}")

    await callback.answer("Удалено")


@r.message(StateFilter(None), F.text == "📣 Актуальные акции")
async def show_promo(message: Message, bot: Bot):
    print(10)
    promos = await redis.lrange("promo:list", 0, -1)
    if not promos:
        await message.answer("❗ Сейчас нет активных акций.")
        return

    for raw in promos:
        promo = json.loads(raw)
        if promo.get("photo"):
            await bot.send_photo(
                chat_id=message.chat.id, photo=promo["photo"], caption=promo["text"]
            )
        else:
            await message.answer(promo["text"])
