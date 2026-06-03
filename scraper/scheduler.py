import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from scraper.crawler import crawl_all
from storage.crud import store_product_images, upsert_product
from storage.db import get_session

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def run_scrape_job():
    logger.info("Starting scheduled scrape job")
    products = await crawl_all()
    logger.info("Crawled %d products total, saving to DB", len(products))

    async with get_session() as session:
        for data in products:
            try:
                product = await upsert_product(session, data)
                await store_product_images(session, product, data.image_urls)
            except Exception as exc:
                logger.error("Error saving product %s: %s", data.product_url, exc)

    logger.info("Scrape job complete")


def start_scheduler():
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        run_scrape_job,
        trigger=CronTrigger(hour=2, minute=0),  # runs daily at 02:00
        id="daily_scrape",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started — daily scrape at 02:00")
    return scheduler


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    scheduler = start_scheduler()
    try:
        loop.run_forever()
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
