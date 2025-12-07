import asyncio

from aiogram import Bot, F, Router, html
from aiogram.enums import ChatAction, ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    Message,
)

from bot.keyboards.keyboard import dk, start
from models.user import User
from settings.config import settings

r = Router()


async def cb_delete_markup_n_send_message(
    callback: CallbackQuery,
    text: str,
    new_parse_mode=ParseMode.HTML,
    new_disable_web_page_preview=False,
    new_reply_markup=None,
):
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.reply(
        text=text,
        parse_mode=new_parse_mode,
        disable_web_page_preview=new_disable_web_page_preview,
        reply_markup=new_reply_markup,
    )


@r.message(Command("start"))
@r.message(CommandStart(deep_link=True, magic=(F.args == "start")))
async def start_message(message: Message, command: CommandObject):
    bot = message.bot
    photo = FSInputFile(settings.STARTPIC_PATH)

    await bot.send_chat_action(chat_id=message.chat.id, action=ChatAction.TYPING)
    await asyncio.sleep(0.2)

    await message.answer_photo(
        photo=photo,
        caption=(
            f"Привет, {html.bold(html.quote(message.from_user.full_name))} 👋\n"
            "Я — бот Datakrat. Помогаю узнавать об акциях, зарабатывать бонусы и получить обратную связь.\n\n"
            "Вот что я умею:\n\n"
            "• 🎁 Даю 5% скидки за подписку на наш канал\n"
            "• 👥 Начисляю 200 бонусных рублей за каждого друга\n"
            "• 📨 Отвечаю на вопросы\n"
            "• 📣 Показываю актуальные акции\n"
            "• 💰 Помогаю проверить бонусный счёт\n"
            "• 🔗 Делюсь полезными материалами\n\n"
            "Выбирай нужный пункт внизу и поехали 🚀\n\n"
            "Ссылка на наш канал: https://t.me/datakratone"
        ),
        reply_markup=start,
    )

    user_id = message.from_user.id
    full_name = message.from_user.full_name

    existing_user = await User.get(user_id=user_id)
    if existing_user:
        return

    # обработка рефералки
    if command.args:
        try:
            referal_user = int(command.args)
            if referal_user != user_id:
                referal = await User.get(user_id=referal_user)
                if referal:
                    await User.change_discount(
                        referal_user, action="add", count=200, x="ref"
                    )
                    await bot.send_message(
                        chat_id=referal_user,
                        text=(
                            f"🎉 Ваш друг {full_name} зарегистрировался по твоей ссылке!\n"
                            "Вы получили +200 рублей на бонусный счет!"
                        ),
                    )
        except ValueError:
            print(f"❌ Невалидный аргумент: {command.args}")

    try:
        member = await bot.get_chat_member(chat_id="@datakratone", user_id=user_id)
        is_subscribed = member.status in ["member", "administrator", "creator"]
    except TelegramBadRequest:
        is_subscribed = False

    discount = 5 if is_subscribed else 0
    await User.add(user_id=user_id, user_name=full_name, discount_chanel=discount)


@r.message(F.text == "🎁 Скидка за подписку")
async def pay_1(message: Message, bot: Bot):
    user_id = message.from_user.id
    try:
        member = await bot.get_chat_member(chat_id="@datakratone", user_id=user_id)
        if member.status in ["member", "administrator", "creator"]:
            await message.reply(
                '✅ Ты уже подписан на наш <a href="https://t.me/datakratone">канал</a> и твоя скидка 5% действует!'
            )
            user = await User.get(user_id=user_id)
            if user:
                await User.update(user_id=user_id, discount_chanel=5)
            else:
                await User.add(
                    user_id=user_id,
                    user_name=message.from_user.full_name,
                    discount_chanel=5,
                    discount_ref=0,
                )
        else:
            await message.reply(
                "🎁 Чтобы получить скидку, подпишитесь на наш Telegram-канал:\n"
                "https://t.me/datakratone",
                parse_mode=None,  # важно: без HTML!
                disable_web_page_preview=False,
                reply_markup=dk,
            )  # включаем плашку

    except TelegramBadRequest as e:
        await message.reply(
            "⚠️ Не удалось проверить подписку. Убедитесь, что Вы подписались на канал: https://t.me/datakratone"
        )
        raise e


@r.callback_query(F.data == "ok")
async def pay_2(callback: CallbackQuery, bot: Bot):
    user_id = callback.from_user.id
    try:
        member = await bot.get_chat_member(chat_id="@datakratone", user_id=user_id)
        print("+")
        if member.status in ["member", "administrator", "creator"]:
            user = await User.get(user_id=user_id)
            x = await User.get_by_discount(user_id=user_id)
            print(x)
            if user:
                if x != 5:
                    await User.update(user_id=user_id, discount_chanel=5)
            else:
                await User.add(
                    user_id=user_id,
                    user_name=callback.message.from_user.full_name,
                    discount_chanel=5,
                )

            await cb_delete_markup_n_send_message(
                callback,
                "💸 Спасибо за подписку! Твоя скидка 5% активна и уже действует!",
            )
        else:
            await cb_delete_markup_n_send_message(
                callback,
                "🎁 Чтобы получить скидку, подпишись на наш Telegram-канал:\nhttps://t.me/datakratone",
                parse_mode=None,
                disable_web_page_preview=False,
                reply_markup=dk,
            )
    except TelegramBadRequest as e:
        await callback.message.reply(
            "⚠️ Не удалось проверить подписку. Убедитесь, что Вы подписались на канал: https://t.me/datakratone"
        )
        raise e


def generate_ref_link(bot_username: str, user_id: int) -> str:
    return f"https://t.me/{bot_username}?start={user_id}"


@r.message(F.text == "👥 Бонус за друга")
async def invite_friend(message: Message):
    bot_user = await message.bot.get_me()
    ref_link = f"https://t.me/{bot_user.username}?start={message.from_user.id}"
    user_id = message.from_user.id

    result = InlineQueryResultArticle(
        id=f"ref-{user_id}",
        title="🎁 Приглашение",
        description="Отправьте ссылку другу и получите бонус",
        input_message_content=InputTextMessageContent(
            message_text=f"🎁 Присоединяйся! Вот ссылка: {ref_link}"
        ),
    )

    await message.answer(
        "👥 Пригласите друга и получите 200 бонусных рублей!",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="📨 Отправить другу",
                        switch_inline_query="Нажмите на 🎁 выше!",
                    ),
                    InlineKeyboardButton(
                        text="Сформировать ссылку", callback_data="copy"
                    ),
                ]
            ]
        ),
    )


@r.inline_query()
async def inline_referral(query: InlineQuery):
    user_id = query.from_user.id
    bot_user = await query.bot.get_me()
    ref_link = f"https://t.me/{bot_user.username}?start={user_id}"
    message_text = f"🎁 Присоединяйся! Вот ссылка: {ref_link}"

    result = InlineQueryResultArticle(
        id=f"ref-{user_id}",
        title="🎁 Приглашение",
        description="Отправьте ссылку другу и получите бонус",
        input_message_content=InputTextMessageContent(message_text=message_text),
    )

    await query.answer(results=[result], cache_time=0)


@r.message(F.text == "📚 Контакты")
async def pay_1(message: Message, bot: Bot):
    texts = [
        "Сайт сервисного центра\nhttps://datakratservice.ru",
        "Оформить заявку на услуги\nhttps://t.me/datakratbot",
        "Telegram-канал\nhttps://t.me/datakratone",
    ]

    for text in texts:
        await bot.send_message(
            chat_id=message.chat.id,
            text=text,
            disable_web_page_preview=False,
            parse_mode=None,
        )


@r.message(F.text == "💰 Мой бонусный счёт")
async def pay_1(message: Message, bot: Bot):
    x = await User.get_field(message.from_user.id, field="discount_ref")
    await message.answer(f"💸 Ваш бонусный счет равен - {x} бонусных рублей!")


@r.callback_query(F.data == "copy")
async def copy_ref_link(callback: CallbackQuery):
    user_id = callback.from_user.id

    ref_link = f"https://t.me/datakratdiscount_bot?start={user_id}"
    await callback.message.answer(f"Ваша личная реферальная ссылка: {ref_link}")
    await callback.answer()


@r.message(F.text == "📝Узнать свой ID")
async def id(message: Message, bot: Bot):
    user = message.from_user.id

    await message.answer(f"📝 Ваш ID - {user}")


@r.message(F.text == "1")
async def any_msg(message: Message):
    await message.reply(f"Chat ID: {message.chat.id}")