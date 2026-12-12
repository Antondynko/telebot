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

SURVEY_YES = "survey_yes"
SURVEY_NO = "survey_no"
FINISH_REPORT = "details_finish"
DETAILS_START = "details_start"


def timezone_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for tz in POPULAR_TIMEZONES:
        builder.button(text=tz, callback_data=f"tz:{tz}")
    builder.button(text="Ввести свой пояс", callback_data=CUSTOM_TZ_CALLBACK)
    builder.adjust(1)
    return builder.as_markup()


def survey_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Да", callback_data=SURVEY_YES)
    builder.button(text="Нет", callback_data=SURVEY_NO)
    builder.adjust(2)
    return builder.as_markup()


def details_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Закончить отчёт", callback_data=FINISH_REPORT)
    builder.button(text="Указать подробности", callback_data=DETAILS_START)
    builder.adjust(1)
    return builder.as_markup()
