import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    bot_token: str
    log_level: str
    db_path: str
    default_survey_time: str
    default_timezone: str


def load_config() -> Config:
    load_dotenv()

    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token:
        raise RuntimeError(
            "BOT_TOKEN не задан. Скопируйте .env.example в .env и укажите токен бота."
        )

    return Config(
        bot_token=bot_token,
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        db_path=os.getenv("DB_PATH", "bot.db"),
        default_survey_time=os.getenv("DEFAULT_SURVEY_TIME", "21:00"),
        default_timezone=os.getenv("DEFAULT_TIMEZONE", "Europe/Moscow"),
    )
