from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

POPULAR_TIMEZONES = [
    "Europe/Moscow",
    "Europe/Kaliningrad",
    "Asia/Yekaterinburg",
    "Asia/Novosibirsk",
    "Asia/Krasnoyarsk",
    "Asia/Vladivostok",
]

CUSTOM_TZ_CALLBACK = "tz_custom"


def timezone_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for tz in POPULAR_TIMEZONES:
        builder.button(text=tz, callback_data=f"tz:{tz}")
    builder.button(text="Ввести свой пояс", callback_data=CUSTOM_TZ_CALLBACK)
    builder.adjust(1)
    return builder.as_markup()
