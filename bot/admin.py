from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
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

from bot.handler import start_message
from models.user import User

r = Router()
ADMIN_IDS = [995534610, 1032573133]
Support = [1032573133]


class Broadcast(StatesGroup):
    waiting_for_content = State()
    waiting_for_confirmation = State()


class Bonus(StatesGroup):
    waiting_for_bonus_plus = State()
    waiting_for_bonus_min = State()
    bonus_in_chat = State()
    id = State()


poll_voters = set()


@r.message(Command("admin"))
async def admin_panel(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return await message.answer("❌ У тебя нет доступа")

    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="Сделать рассылку в бота"),
                KeyboardButton(text="Добавить бонусы в канал по кнопке"),
            ],
            [
                KeyboardButton(text="Добавить бонусные рубли"),
                KeyboardButton(text="Удалить бонусные рубли"),
            ],
            [
                KeyboardButton(text="Добавить акцию"),
                KeyboardButton(text="Показать все акции"),
            ],
            [
                KeyboardButton(text="Отмена"),
                KeyboardButton(text="Узнать сколько бонусных рублей"),
            ],
            [KeyboardButton(text="Старт")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выбери действие",
    )
    await message.answer("📋 Админ-панель", reply_markup=keyboard)


@r.message(F.text == "Отмена")
async def cancel_state(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("🚫 Действие отменено.")
    await admin_panel(message)


@r.message(F.text == "Сделать рассылку в бота")
async def ask_broadcast_content(message: Message, state: FSMContext):
    await state.clear()

    if message.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(Broadcast.waiting_for_content)
    await message.answer(
        "✍️ Пришли сообщение для рассылки (можно с одним фото и подписью)\n"
        "Если действие больше не актуально, то нажми Отмена в меню."
    )


@r.message(Broadcast.waiting_for_content)
async def preview_broadcast(message: Message, state: FSMContext):
    text = message.caption or message.text or "📢"
    photo = message.photo[-1].file_id if message.photo else None

    await state.update_data(text=text, photo=photo)
    await state.set_state(Broadcast.waiting_for_confirmation)

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Отправить", callback_data="confirm_send")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_send")],
        ]
    )

    if photo:
        await message.answer_photo(photo=photo, caption=text, reply_markup=markup)
    else:
        await message.answer(text, reply_markup=markup)


@r.callback_query(F.data == "confirm_send")
async def confirm_send(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    await state.clear()

    users = await User.get_all()
    text = data["text"]
    photo = data.get("photo")
    sent = 0

    for user in users:
        try:
            if photo:
                await bot.send_photo(chat_id=user.user_id, photo=photo, caption=text)
            else:
                await bot.send_message(chat_id=user.user_id, text=text)
            sent += 1
        except Exception as e:
            print(f"⚠️ {user.user_id} — {e}")
    await callback.answer()
    await callback.message.edit_text(f"✅ Рассылка отправлена {sent} пользователям.")


@r.callback_query(F.data == "cancel_send")
async def cancel_send(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer()
    await callback.message.edit_text("❌ Рассылка отменена.")


@r.message(F.text == "Добавить бонусные рубли")
async def ask_bonus_plus(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(Bonus.waiting_for_bonus_plus)
    await message.answer(
        "✍️ Пришли количество бонусов, которые нужно добавить в формате: ID бонусы.(Пример: 99938338 10)\n"
        "Если действие больше не актуально, то нажми Отмена в меню."
    )


@r.message(Bonus.waiting_for_bonus_plus)
async def add_bonus(message: Message, state: FSMContext):
    parts = message.text.strip().split()
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        await message.answer("❗ Введи корректно: ID бонусы")
        return

    user_id = int(parts[0])
    count = int(parts[1])
    await User.change_discount(user_id, action="add", count=count, x="ref")
    await state.clear()
    await message.answer("✅ Бонусы добавлены")


@r.message(F.text == "Удалить бонусные рубли")
async def ask_bonus_min(message: Message, state: FSMContext):
    await state.clear()
    if message.from_user.id not in ADMIN_IDS:
        return
    await state.set_state(Bonus.waiting_for_bonus_min)
    await message.answer(
        "✍️ Пришли количество бонусов, которые нужно удалить в формате: ID бонусы.(Пример: 99938338 10)\n"
        "Если действие больше не актуально, то нажми Отмена в меню."
    )


@r.message(Bonus.waiting_for_bonus_min)
async def remove_bonus(message: Message, state: FSMContext):
    parts = message.text.strip().split()
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        await message.answer("❗ Введи корректно: ID бонусы")
        return

    user_id = int(parts[0])
    count = int(parts[1])
    x = await User.get_field(user_id, "discount_ref")
    if count < x:
        await User.change_discount(user_id, action="remove", count=count, x="ref")
        await state.clear()
        await message.answer("✅ Бонусы удалены")
    else:
        await state.clear()
        await message.answer("У пользавателя нет столько бонусов")


@r.message(F.text == "Добавить бонусы в канал по кнопке")
async def start_poll(message: Message, bot: Bot, state: FSMContext):
    await state.clear()
    if message.from_user.id not in ADMIN_IDS:
        return await message.answer("❌ У тебя нет доступа")

    await state.set_state(Bonus.bonus_in_chat)
    await message.answer(
        "✍️ Пришли количество бонусов, которые нужно добавить в чат\n"
        "Если действие больше не актуально, то нажми Отмена в меню."
    )


poll_voters = set()
poll_bonus_count = 20  # дефолт


@r.message(Bonus.bonus_in_chat)
async def bonus(message: Message, state: FSMContext, bot: Bot):
    global poll_bonus_count, poll_voters

    if not message.text.isdigit():
        return await message.answer("❗ Введи число бонусов цифрами")

    poll_bonus_count = int(message.text)
    poll_voters.clear()

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎁 Получить бонус", callback_data="poll_bonus")]
        ]
    )
    await bot.send_message(
        chat_id="@datakratone",
        text=f"Нажми на кнопку ниже, чтобы получить {poll_bonus_count} бонусов за участие в опросе!",
        reply_markup=markup,
    )

    await state.clear()
    await message.answer("Кнопка отправлена в канал.")


@r.callback_query(F.data == "poll_bonus")
async def give_poll_bonus(callback: CallbackQuery):
    user_id = callback.from_user.id
    full_name = callback.from_user.full_name

    if user_id in poll_voters:
        return await callback.answer("Ты уже получил бонус 😊", show_alert=True)

    existing_user = await User.get(user_id=user_id)
    if existing_user:
        await User.change_discount(
            user_id, action="add", count=poll_bonus_count, x="ref"
        )
    else:
        await User.add(
            user_id=user_id, user_name=full_name, discount_ref=poll_bonus_count
        )

    poll_voters.add(user_id)
    await callback.answer(
        f"✅ Тебе начислено {poll_bonus_count} бонусов!", show_alert=True
    )


@r.message(F.text == "Узнать сколько бонусных рублей")
async def pay_1(message: Message, bot: Bot, state: FSMContext):
    await state.set_state(Bonus.id)
    await message.answer(
        "✍️ Пришли id человек\n"
        "Если действие больше не актуально, то нажми Отмена в меню."
    )


@r.message(Bonus.id)
async def x(message: Message, bot: Bot, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("❗ Введи число id цифрами")
    count = int(message.text)
    await state.update_data(id=count)

    data = await state.get_data()
    id = data.get("id")

    x = await User.get_field(id, field="discount_ref")
    await state.clear()
    await message.answer(f"У пользователя {id} {x} бонусных рублей")


@r.message(F.text == "Старт")
async def menu(message: Message):
    command = CommandObject(command=None, args=None)
    await start_message(message, command)
