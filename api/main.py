import logging

from fastapi import FastAPI

from api.routes.health import router as health_router
from api.routes.products import router as products_router
from api.routes.scrape import router as scrape_router

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Fashion Scraper API", version="1.0.0")

app.include_router(health_router)
app.include_router(products_router)
app.include_router(scrape_router)
