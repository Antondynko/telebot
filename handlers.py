from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

router = Router()

GREETING_PLACEHOLDER = "Здравствуйте! Бот скоро заработает."


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    await message.answer(GREETING_PLACEHOLDER)
