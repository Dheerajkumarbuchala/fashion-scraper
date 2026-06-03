import logging

from fastapi import APIRouter, BackgroundTasks

from api.schemas import ScrapeResponse

router = APIRouter(prefix="/scrape", tags=["scrape"])
logger = logging.getLogger(__name__)


@router.post("/trigger", response_model=ScrapeResponse)
async def trigger_scrape(background_tasks: BackgroundTasks):
    """Manually trigger a full scrape job (runs in background)."""
    from scraper.scheduler import run_scrape_job
    background_tasks.add_task(run_scrape_job)
    return ScrapeResponse(message="Scrape job started in background")
