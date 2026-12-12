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

REPORT_DATE_PREFIX = "report_date:"
REPORT_CSV_CALLBACK = "report_csv"

SETTINGS_TIME_CALLBACK = "settings_time"
SETTINGS_TZ_CALLBACK = "settings_tz"
SETTINGS_CANCEL_CALLBACK = "settings_cancel"
SETTINGS_TZ_CUSTOM_CALLBACK = "settings_tz_custom"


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


PAIN_YES = "pain_yes"
PAIN_NO = "pain_no"

DURATIONS = [
    ("Долго", "duration_long", "long"),
    ("Только что начала", "duration_just_started", "just_started"),
    ("С недавнего времени", "duration_recent", "recent"),
]

LOCATIONS = [
    ("Слева", "location_left", "left"),
    ("Справа", "location_right", "right"),
    ("Затылок", "location_back", "back"),
    ("За лбом", "location_forehead", "forehead"),
    ("Вся голова", "location_whole", "whole"),
    ("За левым глазом", "location_left_eye", "left_eye"),
    ("За правым глазом", "location_right_eye", "right_eye"),
]

CAUSES = [
    "Стресс / эмоциональное напряжение",
    "Недосып / плохой сон",
    "Переутомление",
    "Голод / пропуск приёма пищи",
    "Обезвоживание",
    "Погода / перемена атмосферного давления",
    "Гормональные изменения (менструация)",
    "Громкий шум",
    "Алкоголь",
    "Болезнь (простуда и т.п.)",
    "Физическое напряжение / нагрузка",
]

CAUSE_OTHER = "cause_other"
CAUSES_DONE = "causes_done"
CAUSE_UNCHECKED = "⬜"
CAUSE_CHECKED = "✅"


def _finish_button(builder: InlineKeyboardBuilder) -> None:
    builder.button(text="Закончить отчёт", callback_data=FINISH_REPORT)


def painkiller_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Да", callback_data=PAIN_YES)
    builder.button(text="Нет", callback_data=PAIN_NO)
    _finish_button(builder)
    builder.adjust(2, 1)
    return builder.as_markup()


def duration_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for label, callback in DURATIONS:
        builder.button(text=label, callback_data=callback)
    _finish_button(builder)
    builder.adjust(1, 1, 1, 1)
    return builder.as_markup()


def location_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for label, callback in LOCATIONS:
        builder.button(text=label, callback_data=callback)
    _finish_button(builder)
    builder.adjust(1, 1, 1, 1, 1, 1, 1, 1)
    return builder.as_markup()


def causes_keyboard(selected: list[str]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for index, label in enumerate(CAUSES):
        mark = CAUSE_CHECKED if label in selected else CAUSE_UNCHECKED
        builder.button(text=f"{mark} {label}", callback_data=f"cause:{index}")
    builder.button(text="Другое", callback_data=CAUSE_OTHER)
    builder.button(text="Готово", callback_data=CAUSES_DONE)
    _finish_button(builder)
    builder.adjust(1)
    return builder.as_markup()


def comment_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _finish_button(builder)
    builder.adjust(1)
    return builder.as_markup()


def report_dates_keyboard(dates: list[str]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for date in dates:
        builder.button(
            text=date, callback_data=f"{REPORT_DATE_PREFIX}{date}"
        )
    builder.button(text="📎 Скачать CSV", callback_data=REPORT_CSV_CALLBACK)
    builder.adjust(1)
    return builder.as_markup()


def settings_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Изменить время", callback_data=SETTINGS_TIME_CALLBACK)
    builder.button(text="Изменить пояс", callback_data=SETTINGS_TZ_CALLBACK)
    builder.button(text="Отмена", callback_data=SETTINGS_CANCEL_CALLBACK)
    builder.adjust(1)
    return builder.as_markup()


def settings_timezone_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for tz in POPULAR_TIMEZONES:
        builder.button(text=tz, callback_data=f"stz:{tz}")
    builder.button(
        text="Ввести свой пояс", callback_data=SETTINGS_TZ_CUSTOM_CALLBACK
    )
    builder.adjust(1)
    return builder.as_markup()
