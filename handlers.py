import logging
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from db import (
    create_user,
    get_entry,
    get_entries_with_headache,
    get_user,
    save_entry,
    update_user_settings,
)
from keyboards import (
    CAUSE_OTHER,
    CAUSES,
    CAUSES_DONE,
    CUSTOM_TZ_CALLBACK,
    DETAILS_START,
    DURATIONS,
    FINISH_REPORT,
    LOCATIONS,
    PAIN_NO,
    PAIN_YES,
    REPORT_CSV_CALLBACK,
    REPORT_DATE_PREFIX,
    SETTINGS_CANCEL_CALLBACK,
    SETTINGS_TIME_CALLBACK,
    SETTINGS_TZ_CALLBACK,
    SETTINGS_TZ_CUSTOM_CALLBACK,
    SURVEY_NO,
    SURVEY_YES,
    causes_keyboard,
    comment_keyboard,
    details_keyboard,
    duration_keyboard,
    location_keyboard,
    painkiller_keyboard,
    report_dates_keyboard,
    settings_keyboard,
    settings_timezone_keyboard,
    timezone_keyboard,
)
from reports import build_csv, format_entry_details
from scheduler import reschedule_user

router = Router()

logger = logging.getLogger(__name__)

DEFAULT_SURVEY_TIME = "21:00"

TZ_PROMPT = "Выберите часовой пояс:"
TZ_CUSTOM_PROMPT = "Введите свой пояс (IANA), например Europe/Moscow:"
TZ_INVALID = "Пояс не распознан, попробуйте ещё раз."
WELCOME_NEW = (
    "Здравствуйте! Регистрация завершена. "
    "Я буду ежедневно спрашивать, болела ли у Вас голова.\n\n"
    "Команды:\n/report — статистика и отчёт\n/settings — настройки"
)
WELCOME_BACK = (
    "С возвращением! Я слежу за Вашей головной болью.\n\n"
    "Команды:\n/report — статистика и отчёт\n/settings — настройки"
)

RECORDED_DAY = "Записал. Хорошего дня!"
RECORDED_EVENING = "Записал. Хорошего вечера!"
EVENING_HOUR = 18

PAINKILLER_ASK = "Принимали обезболивающее?"
DURATION_ASK = "Как долго болит?"
LOCATION_ASK = "В какой части болит?"
CAUSES_ASK = "Предполагаемые причины:"
CAUSES_OTHER_ASK = "Напишите причину:"
COMMENT_ASK = "Комментарий (можно пропустить):"


class Registration(StatesGroup):
    waiting_timezone = State()
    waiting_custom_timezone = State()


class Details(StatesGroup):
    painkiller = State()
    duration = State()
    location = State()
    causes = State()
    causes_other = State()
    comment = State()


class Settings(StatesGroup):
    waiting_time = State()
    waiting_timezone = State()
    waiting_timezone_custom = State()


SETTINGS_MENU = "Текущие настройки: время опроса — {time}, часовой пояс — {tz}"
SETTINGS_TIME_ASK = "Введите время опроса в формате ЧЧ:ММ (например, 21:00):"
SETTINGS_TIME_INVALID = "Неверный формат, введите ЧЧ:ММ (например, 21:00)"
SETTINGS_TIME_UPDATED = "Время обновлено: {time}"
SETTINGS_TZ_UPDATED = "Часовой пояс обновлён: {tz}"
SETTINGS_CANCELED = "Настройки не изменены."


_DURATION_BY_CALLBACK = {callback: value for _, callback, value in DURATIONS}
_LOCATION_BY_CALLBACK = {callback: value for _, callback, value in LOCATIONS}


def _is_valid_timezone(name: str) -> bool:
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return False
    return True


@router.message(CommandStart())
async def handle_start(message: Message, state: FSMContext) -> None:
    user = await get_user(message.from_user.id)
    if user is not None:
        await message.answer(WELCOME_BACK)
        return
    await state.set_state(Registration.waiting_timezone)
    await message.answer(TZ_PROMPT, reply_markup=timezone_keyboard())


@router.callback_query(F.data.startswith("tz:"))
async def handle_timezone_choice(callback: CallbackQuery, state: FSMContext) -> None:
    tz_name = callback.data.split(":", 1)[1]
    await _finish_registration(callback.message, tz_name, state)
    await callback.answer()


@router.callback_query(F.data == CUSTOM_TZ_CALLBACK)
async def handle_custom_timezone(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Registration.waiting_custom_timezone)
    await callback.message.answer(TZ_CUSTOM_PROMPT)
    await callback.answer()


@router.message(Registration.waiting_custom_timezone)
async def handle_custom_timezone_input(message: Message, state: FSMContext) -> None:
    tz_name = message.text.strip()
    if not _is_valid_timezone(tz_name):
        logger.warning("user=%s invalid timezone '%s'", message.from_user.id, tz_name)
        await message.answer(TZ_INVALID)
        return
    await _finish_registration(message, tz_name, state)


async def _finish_registration(message: Message, timezone: str, state: FSMContext) -> None:
    await create_user(message.from_user.id, timezone, DEFAULT_SURVEY_TIME)
    await state.clear()
    await message.answer(WELCOME_NEW)


def today_local(timezone: str) -> str:
    return datetime.now(ZoneInfo(timezone)).strftime("%Y-%m-%d")


def _daytime_greeting(timezone: str) -> str:
    hour = datetime.now(ZoneInfo(timezone)).hour
    return RECORDED_EVENING if hour >= EVENING_HOUR else RECORDED_DAY


@router.callback_query(F.data == SURVEY_NO)
async def handle_survey_no(callback: CallbackQuery) -> None:
    user = await get_user(callback.from_user.id)
    if user is None:
        await callback.answer()
        return
    await save_entry(callback.from_user.id, today_local(user["timezone"]), had_headache=0)
    await callback.message.answer(_daytime_greeting(user["timezone"]))
    await callback.answer()


@router.callback_query(F.data == SURVEY_YES)
async def handle_survey_yes(callback: CallbackQuery) -> None:
    user = await get_user(callback.from_user.id)
    if user is None:
        await callback.answer()
        return
    await save_entry(callback.from_user.id, today_local(user["timezone"]), had_headache=1)
    await callback.message.answer("Голова болит. Укажем подробности?", reply_markup=details_keyboard())
    await callback.answer()


@router.callback_query(F.data == FINISH_REPORT)
async def handle_finish_report(callback: CallbackQuery, state: FSMContext) -> None:
    user = await get_user(callback.from_user.id)
    if user is None:
        await callback.answer()
        return
    current_state = await state.get_state()
    if current_state is not None:
        logger.info(
            "details finished user=%s step=%s",
            callback.from_user.id,
            current_state.split(":")[-1],
        )
    await state.clear()
    await callback.message.answer(_daytime_greeting(user["timezone"]))
    await callback.answer()


async def _save_details(user_id: int, timezone: str, **fields) -> None:
    await save_entry(user_id, today_local(timezone), had_headache=1, **fields)


def _toggle_causes(selected: list[str], label: str) -> list[str]:
    if label in selected:
        return [cause for cause in selected if cause != label]
    return selected + [label]


@router.callback_query(F.data == DETAILS_START)
async def handle_details_start(callback: CallbackQuery, state: FSMContext) -> None:
    user = await get_user(callback.from_user.id)
    if user is None:
        await callback.answer()
        return
    await state.set_state(Details.painkiller)
    await callback.message.answer(PAINKILLER_ASK, reply_markup=painkiller_keyboard())
    await callback.answer()


@router.callback_query(Details.painkiller, F.data.in_({PAIN_YES, PAIN_NO}))
async def handle_painkiller(callback: CallbackQuery, state: FSMContext) -> None:
    user = await get_user(callback.from_user.id)
    if user is None:
        await callback.answer()
        return
    value = 1 if callback.data == PAIN_YES else 0
    await _save_details(callback.from_user.id, user["timezone"], painkiller=value)
    await state.set_state(Details.duration)
    await callback.message.answer(DURATION_ASK, reply_markup=duration_keyboard())
    await callback.answer()


@router.callback_query(Details.duration, F.data.in_(_DURATION_BY_CALLBACK))
async def handle_duration(callback: CallbackQuery, state: FSMContext) -> None:
    user = await get_user(callback.from_user.id)
    if user is None:
        await callback.answer()
        return
    await _save_details(
        callback.from_user.id,
        user["timezone"],
        duration=_DURATION_BY_CALLBACK[callback.data],
    )
    await state.set_state(Details.location)
    await callback.message.answer(LOCATION_ASK, reply_markup=location_keyboard())
    await callback.answer()


@router.callback_query(Details.location, F.data.in_(_LOCATION_BY_CALLBACK))
async def handle_location(callback: CallbackQuery, state: FSMContext) -> None:
    user = await get_user(callback.from_user.id)
    if user is None:
        await callback.answer()
        return
    await _save_details(
        callback.from_user.id,
        user["timezone"],
        location=_LOCATION_BY_CALLBACK[callback.data],
    )
    await state.set_state(Details.causes)
    await callback.message.answer(CAUSES_ASK, reply_markup=causes_keyboard([]))
    await callback.answer()


@router.callback_query(Details.causes, F.data.startswith("cause:"))
async def handle_cause_toggle(callback: CallbackQuery, state: FSMContext) -> None:
    index = int(callback.data.split(":", 1)[1])
    label = CAUSES[index]
    data = await state.get_data()
    selected = _toggle_causes(list(data.get("causes", [])), label)
    await state.update_data(causes=selected)
    await callback.message.edit_reply_markup(
        reply_markup=causes_keyboard(selected)
    )
    await callback.answer()


@router.callback_query(Details.causes, F.data == CAUSE_OTHER)
async def handle_cause_other(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Details.causes_other)
    await callback.message.answer(CAUSES_OTHER_ASK)
    await callback.answer()


@router.message(Details.causes_other)
async def handle_causes_other_input(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    if not text:
        await message.answer(CAUSES_OTHER_ASK)
        return
    data = await state.get_data()
    selected = list(data.get("causes", [])) + [text]
    await state.update_data(causes=selected)
    await state.set_state(Details.causes)
    await message.answer(CAUSES_ASK, reply_markup=causes_keyboard(selected))


@router.callback_query(Details.causes, F.data == CAUSES_DONE)
async def handle_causes_done(callback: CallbackQuery, state: FSMContext) -> None:
    user = await get_user(callback.from_user.id)
    if user is None:
        await callback.answer()
        return
    data = await state.get_data()
    selected = list(data.get("causes", []))
    await _save_details(callback.from_user.id, user["timezone"], causes=selected)
    await state.set_state(Details.comment)
    await callback.message.answer(COMMENT_ASK, reply_markup=comment_keyboard())
    await callback.answer()


@router.message(Details.comment)
async def handle_comment(message: Message, state: FSMContext) -> None:
    user = await get_user(message.from_user.id)
    if user is None:
        await state.clear()
        return
    await _save_details(
        message.from_user.id, user["timezone"], comment=message.text
    )
    await state.clear()
    await message.answer(_daytime_greeting(user["timezone"]))


REPORT_EMPTY = "Пока нет записей о головной боли."
REPORT_LIST_TITLE = "Даты, когда болела голова:"
REPORT_NOT_FOUND = "Запись за этот день не найдена."
CSV_FILENAME = "headache_report.csv"


@router.message(Command("report"))
async def handle_report(message: Message) -> None:
    entries = await get_entries_with_headache(message.from_user.id)
    if not entries:
        await message.answer(REPORT_EMPTY)
        return
    dates = [entry["date"] for entry in entries]
    await message.answer(
        REPORT_LIST_TITLE, reply_markup=report_dates_keyboard(dates)
    )


@router.callback_query(F.data.startswith(REPORT_DATE_PREFIX))
async def handle_report_date(callback: CallbackQuery) -> None:
    date = callback.data.split(":", 1)[1]
    entry = await get_entry(callback.from_user.id, date)
    if entry is None:
        await callback.message.answer(REPORT_NOT_FOUND)
    else:
        await callback.message.answer(format_entry_details(entry))
    await callback.answer()


@router.callback_query(F.data == REPORT_CSV_CALLBACK)
async def handle_report_csv(callback: CallbackQuery) -> None:
    entries = await get_entries_with_headache(callback.from_user.id)
    csv_bytes = build_csv(entries)
    await callback.message.answer_document(
        BufferedInputFile(csv_bytes, filename=CSV_FILENAME)
    )
    logger.info("report csv user=%s rows=%s", callback.from_user.id, len(entries))
    await callback.answer()


NOT_REGISTERED = "Сначала зарегистрируйтесь: /start"


def _parse_survey_time(text: str | None) -> str | None:
    value = (text or "").strip()
    if not value:
        return None
    try:
        datetime.strptime(value, "%H:%M")
    except ValueError:
        return None
    return value


async def _reschedule_after_update(
    user_id: int, scheduler: AsyncIOScheduler, bot: Bot
) -> None:
    user = await get_user(user_id)
    reschedule_user(scheduler, bot, user)


@router.message(Command("settings"))
async def handle_settings(message: Message) -> None:
    user = await get_user(message.from_user.id)
    if user is None:
        await message.answer(NOT_REGISTERED)
        return
    await message.answer(
        SETTINGS_MENU.format(time=user["survey_time"], tz=user["timezone"]),
        reply_markup=settings_keyboard(),
    )


@router.callback_query(F.data == SETTINGS_TIME_CALLBACK)
async def handle_settings_time_start(
    callback: CallbackQuery, state: FSMContext
) -> None:
    user = await get_user(callback.from_user.id)
    if user is None:
        await callback.answer()
        return
    await state.set_state(Settings.waiting_time)
    await callback.message.answer(SETTINGS_TIME_ASK)
    await callback.answer()


@router.message(Settings.waiting_time)
async def handle_settings_time_input(
    message: Message, state: FSMContext, scheduler: AsyncIOScheduler, bot: Bot
) -> None:
    value = _parse_survey_time(message.text)
    if value is None:
        logger.warning(
            "settings invalid time user=%s value='%s'",
            message.from_user.id,
            message.text,
        )
        await message.answer(SETTINGS_TIME_INVALID)
        return
    await update_user_settings(message.from_user.id, survey_time=value)
    await _reschedule_after_update(message.from_user.id, scheduler, bot)
    await state.clear()
    await message.answer(SETTINGS_TIME_UPDATED.format(time=value))


@router.callback_query(F.data == SETTINGS_TZ_CALLBACK)
async def handle_settings_tz_start(
    callback: CallbackQuery, state: FSMContext
) -> None:
    user = await get_user(callback.from_user.id)
    if user is None:
        await callback.answer()
        return
    await state.set_state(Settings.waiting_timezone)
    await callback.message.answer(
        TZ_PROMPT, reply_markup=settings_timezone_keyboard()
    )
    await callback.answer()


@router.callback_query(Settings.waiting_timezone, F.data.startswith("stz:"))
async def handle_settings_tz_choice(
    callback: CallbackQuery, state: FSMContext, scheduler: AsyncIOScheduler, bot: Bot
) -> None:
    timezone = callback.data.split(":", 1)[1]
    await update_user_settings(callback.from_user.id, timezone=timezone)
    await _reschedule_after_update(callback.from_user.id, scheduler, bot)
    await state.clear()
    await callback.message.answer(SETTINGS_TZ_UPDATED.format(tz=timezone))
    await callback.answer()


@router.callback_query(
    Settings.waiting_timezone, F.data == SETTINGS_TZ_CUSTOM_CALLBACK
)
async def handle_settings_tz_custom_start(
    callback: CallbackQuery, state: FSMContext
) -> None:
    await state.set_state(Settings.waiting_timezone_custom)
    await callback.message.answer(TZ_CUSTOM_PROMPT)
    await callback.answer()


@router.message(Settings.waiting_timezone_custom)
async def handle_settings_tz_custom_input(
    message: Message, state: FSMContext, scheduler: AsyncIOScheduler, bot: Bot
) -> None:
    timezone = (message.text or "").strip()
    if not _is_valid_timezone(timezone):
        logger.warning(
            "settings invalid timezone user=%s value='%s'",
            message.from_user.id,
            timezone,
        )
        await message.answer(TZ_INVALID)
        return
    await update_user_settings(message.from_user.id, timezone=timezone)
    await _reschedule_after_update(message.from_user.id, scheduler, bot)
    await state.clear()
    await message.answer(SETTINGS_TZ_UPDATED.format(tz=timezone))


@router.callback_query(F.data == SETTINGS_CANCEL_CALLBACK)
async def handle_settings_cancel(
    callback: CallbackQuery, state: FSMContext
) -> None:
    await state.clear()
    await callback.message.answer(SETTINGS_CANCELED)
    await callback.answer()
