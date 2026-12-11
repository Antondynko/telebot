import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import ErrorEvent

from config import load_config
from db import init_db
from handlers import router

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

ERROR_MESSAGE = "Что-то пошло не так, попробуйте позже."


def configure_logging(log_level: str) -> None:
    logging.basicConfig(
        level=log_level,
        format=LOG_FORMAT,
    )


async def main() -> None:
    config = load_config()
    configure_logging(config.log_level)

    logger = logging.getLogger(__name__)
    logger.info("bot starting")

    await init_db(config.db_path)
    logger.info("database initialized")

    bot = Bot(token=config.bot_token)
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    dispatcher.errors.register(handle_error)

    await dispatcher.start_polling(bot)
    logger.info("bot stopped")


async def handle_error(event: ErrorEvent) -> None:
    logger = logging.getLogger(__name__)
    logger.error("handler error", exc_info=event.exception)
    if event.update.message is not None:
        await event.update.message.answer(ERROR_MESSAGE)


if __name__ == "__main__":
    asyncio.run(main())
