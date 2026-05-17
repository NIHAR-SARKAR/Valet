"""Lightweight APScheduler wrapper."""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from app.config import settings
from app.logger import get_logger

logger = get_logger("scheduler")
_scheduler: AsyncIOScheduler | None = None


def get_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler()
    return _scheduler


def start_scheduler() -> None:
    if not settings.scheduler_enabled:
        logger.info("Scheduler disabled by configuration")
        return
    sched = get_scheduler()
    if not sched.running:
        sched.start()
        logger.info("Scheduler started")


def stop_scheduler() -> None:
    sched = get_scheduler()
    if sched.running:
        sched.shutdown(wait=False)
        logger.info("Scheduler stopped")


def add_job(func, trigger, id: str, **kwargs):
    sched = get_scheduler()
    try:
        sched.add_job(func, trigger, id=id, replace_existing=True, **kwargs)
        logger.info(f"Scheduled job {id}")
    except Exception as exc:
        logger.error(f"Failed to schedule {id}: {exc}")
