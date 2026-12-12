import logging
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from db import get_all_users
from keyboards import survey_keyboard

logger = logging.getLogger(__name__)

SURVEY_PROMPT = "Здравствуйте, у Вас болела голова?"


def _job_id(user_id: int) -> str:
    return f"survey:{user_id}"


async def send_survey(bot, user_id: int) -> None:
    await bot.send_message(user_id, SURVEY_PROMPT, reply_markup=survey_keyboard())
    logger.info("survey sent user=%s", user_id)


def reschedule_user(scheduler: AsyncIOScheduler, bot, user: dict) -> None:
    hour, minute = map(int, user["survey_time"].split(":"))
    timezone = ZoneInfo(user["timezone"])
    scheduler.add_job(
        send_survey,
        CronTrigger(hour=hour, minute=minute, timezone=timezone),
        id=_job_id(user["user_id"]),
        replace_existing=True,
        kwargs={"bot": bot, "user_id": user["user_id"]},
    )


async def restore_jobs(scheduler: AsyncIOScheduler, bot) -> None:
    users = await get_all_users()
    for user in users:
        try:
            reschedule_user(scheduler, bot, user)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            logger.warning("user=%s bad timezone '%s': %s",
                           user["user_id"], user["timezone"], exc)
            continue
    logger.info("restored %d survey jobs for %d users",
                len(scheduler.get_jobs()), len(users))
