from typing import List

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)

from bot.admin import Support
from bot.keyboards.keyboard import start

r = Router()


class AdminReplyState(StatesGroup):
    waiting_for_text = State()


class UserSupport(StatesGroup):
    waiting_for_question = State()


@r.message(F.text == "❌ Отмена")
async def cancel_state(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🚫 Действие отменено. Выберите другой пункт меню:", reply_markup=start
    )


@r.message(F.text == "❓ Задать вопрос")
async def start_support_question(message: Message, state: FSMContext):
    await state.set_state(UserSupport.waiting_for_question)
    await state.update_data(question_parts=[])
    cancel_kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Отмена")]], resize_keyboard=True
    )
    await message.answer(
        "✍️ Напишите свой вопрос, на который ответит наш консультант. Можно отправить текст и/или несколько фото.",
        reply_markup=cancel_kb,
    )


@r.message(UserSupport.waiting_for_question)
async def collect_question_parts(
    message: Message, state: FSMContext, album: List[Message] = None
):
    if message.text and message.text.strip() == "❌ Отмена":
        await cancel_state(message, state)
        return

    data = await state.get_data()
    question_parts = data.get("question_parts", [])

    if album:
        for msg in album:
            if msg.photo:
                question_parts.append(
                    {
                        "type": "photo",
                        "file_id": msg.photo[-1].file_id,
                        "caption": msg.caption or "",
                    }
                )
    elif message.photo:
        question_parts.append(
            {
                "type": "photo",
                "file_id": message.photo[-1].file_id,
                "caption": message.caption or "",
            }
        )
    elif message.text:
        question_parts.append({"type": "text", "content": message.text.strip()})

    await state.update_data(question_parts=question_parts)
    await finish_support_question(message, state, message.bot)


async def finish_support_question(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    question_parts = data.get("question_parts", [])
    user = message.from_user

    if not question_parts:
        await message.answer("❗ Пожалуйста, отправьте фото и/или текст.")
        return

    for admin_id in Support:
        try:
            markup = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="✉️ Ответить", callback_data=f"reply_prompt_{user.id}"
                        )
                    ]
                ]
            )

            await bot.send_message(
                admin_id,
                f"📩 Новый вопрос от @{user.username or 'без ника'} (ID: {user.id}):",
                reply_markup=markup,
            )

            for part in question_parts:
                if part["type"] == "photo":
                    await bot.send_photo(
                        admin_id, photo=part["file_id"], caption=part["caption"]
                    )
                elif part["type"] == "text":
                    await bot.send_message(admin_id, part["content"])

        except Exception as e:
            print(f"❗ Не удалось отправить вопрос админу {admin_id}: {e}")

    await state.clear()
    await message.answer(
        "✅ Спасибо! Мы передали Ваш вопрос консультанту.", reply_markup=start
    )


@r.callback_query(F.data.startswith("reply_prompt_"))
async def show_reply_fsm(callback: CallbackQuery, state: FSMContext):
    user_id = int(callback.data.split("_")[-1])
    await state.set_state(AdminReplyState.waiting_for_text)
    await state.update_data(target_user_id=user_id)
    await callback.answer()
    await callback.message.answer(f"✏️ Напиши ответ для пользователя {user_id}:")


@r.message(AdminReplyState.waiting_for_text)
async def handle_admin_reply_text(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    user_id = data.get("target_user_id")
    text = message.text.strip()

    try:
        await bot.send_message(user_id, f"📬 Поступил ответ от консультанта:\n{text}")
        await message.answer("✅ Ответ отправлен.")
    except Exception as e:
        await message.answer(f"❌ Не удалось отправить ответ: {e}")

    await state.clear()
