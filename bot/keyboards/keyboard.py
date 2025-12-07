from aiogram import Router
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

r = Router()
start = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="🎁 Скидка за подписку"),
            KeyboardButton(text="👥 Бонус за друга"),
        ],
        [
            KeyboardButton(text="❓ Задать вопрос"),
            KeyboardButton(text="📣 Актуальные акции"),
        ],
        [
            KeyboardButton(text="📚 Контакты"),
            KeyboardButton(text="💰 Мой бонусный счёт"),
        ],
        [KeyboardButton(text="📝Узнать свой ID")],
    ],
    resize_keyboard=True,
    input_field_placeholder="👇 Выберите пункт меню",
)

dk = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Проверить подписку на ТГ-канал", callback_data="ok"
            )
        ],
    ]
)


def referral_keyboard(ref_link: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📨 Отправить другу", switch_inline_query="")]
        ]
    )
