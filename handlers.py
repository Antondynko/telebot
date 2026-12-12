import logging
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from db import create_user, get_user, save_entry
from keyboards import (
    CUSTOM_TZ_CALLBACK,
    DETAILS_START,
    FINISH_REPORT,
    SURVEY_NO,
    SURVEY_YES,
    details_keyboard,
    timezone_keyboard,
)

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
DETAILS_PLACEHOLDER = "Скоро добавим подробности"
EVENING_HOUR = 18


class Registration(StatesGroup):
    waiting_timezone = State()
    waiting_custom_timezone = State()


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
async def handle_finish_report(callback: CallbackQuery) -> None:
    user = await get_user(callback.from_user.id)
    if user is None:
        await callback.answer()
        return
    await callback.message.answer(_daytime_greeting(user["timezone"]))
    await callback.answer()


@router.callback_query(F.data == DETAILS_START)
async def handle_details_start(callback: CallbackQuery) -> None:
    await callback.message.answer(DETAILS_PLACEHOLDER)
    await callback.answer()
