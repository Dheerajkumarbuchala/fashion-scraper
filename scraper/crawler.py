import asyncio
import logging
import random
from typing import List

import httpx
from dotenv import load_dotenv
from playwright.async_api import async_playwright

from scraper.parser import ProductData, parse_product_page

load_dotenv()

logger = logging.getLogger(__name__)

CATEGORY_URLS = {
    "mens-shirts":   "https://www.gap.com/browse/category.do?cid=1096682",
    "mens-pants":    "https://www.gap.com/browse/category.do?cid=1049556",
    "mens-shorts":   "https://www.gap.com/browse/category.do?cid=1049558",
    "womens-tops":   "https://www.gap.com/browse/category.do?cid=1049524",
    "womens-pants":  "https://www.gap.com/browse/category.do?cid=1049530",
    "womens-dresses":"https://www.gap.com/browse/category.do?cid=1049534",
}

import os
DELAY_MIN = float(os.getenv("SCRAPE_DELAY_MIN", "1.0"))
DELAY_MAX = float(os.getenv("SCRAPE_DELAY_MAX", "3.0"))
MAX_PRODUCTS = int(os.getenv("MAX_PRODUCTS_PER_RUN", "200"))


async def _random_delay():
    await asyncio.sleep(random.uniform(DELAY_MIN, DELAY_MAX))


async def _collect_product_links(page, category_url: str) -> List[str]:
    """Navigate category page, scroll to bottom, collect all product card hrefs."""
    await page.goto(category_url, wait_until="domcontentloaded", timeout=60000)
    await asyncio.sleep(3)  # let JS render initial products

    # Scroll to trigger lazy-load
    prev_height = 0
    for _ in range(20):
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await asyncio.sleep(1.5)
        height = await page.evaluate("document.body.scrollHeight")
        if height == prev_height:
            break
        prev_height = height

    # Click "Load More" if present
    for _ in range(10):
        btn = await page.query_selector("button[data-testid='load-more-button']")
        if not btn:
            break
        await btn.click()
        await asyncio.sleep(2)

    all_links = await page.eval_on_selector_all(
        "a[data-testid='product-card-link'], a[href*='/products/']",
        "els => els.map(e => e.href)"
    )
    # Only keep links that are actually on gap.com
    links = [l for l in all_links if "gap.com" in l]
    return list(dict.fromkeys(links))  # deduplicate while preserving order


async def _scrape_product(page, url: str) -> ProductData | None:
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await _random_delay()
        html = await page.content()
        return parse_product_page(html, url)
    except Exception as exc:
        logger.warning("Failed to scrape %s: %s", url, exc)
        return None


async def crawl_category(category_slug: str) -> List[ProductData]:
    """Crawl a single GAP category and return a list of ProductData."""
    url = CATEGORY_URLS.get(category_slug)
    if not url:
        raise ValueError(f"Unknown category slug: {category_slug}")

    results: List[ProductData] = []

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
            locale="en-US",
            extra_http_headers={"Accept-Language": "en-US,en;q=0.9"},
        )
        page = await context.new_page()

        logger.info("Collecting product links for %s", category_slug)
        links = await _collect_product_links(page, url)
        links = links[:MAX_PRODUCTS]
        logger.info("Found %d product links", len(links))

        for link in links:
            await _random_delay()
            product = await _scrape_product(page, link)
            if product:
                results.append(product)

        await browser.close()

    logger.info("Crawled %d products for %s", len(results), category_slug)
    return results


async def crawl_all() -> List[ProductData]:
    """Crawl all configured GAP categories."""
    all_products: List[ProductData] = []
    for slug in CATEGORY_URLS:
        products = await crawl_category(slug)
        all_products.extend(products)
    return all_products
