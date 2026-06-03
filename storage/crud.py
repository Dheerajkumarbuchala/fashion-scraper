import logging
from typing import List, Optional
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from classifier.clip_tagger import classify_image
from classifier.deduplicator import compute_hash, find_duplicate
from scraper.parser import ProductData
from storage.models import Product, ProductImage
from storage.s3_uploader import upload_image

logger = logging.getLogger(__name__)


async def upsert_product(session: AsyncSession, data: ProductData) -> Product:
    """Insert or update a product by product_url."""
    stmt = (
        insert(Product)
        .values(
            retailer=data.retailer,
            name=data.name,
            category=None,  # filled after image classification
            price=data.price,
            colors=data.colors,
            sizes=data.sizes,
            product_url=data.product_url,
        )
        .on_conflict_do_update(
            index_elements=["product_url"],
            set_=dict(
                name=data.name,
                price=data.price,
                colors=data.colors,
                sizes=data.sizes,
            ),
        )
        .returning(Product)
    )
    result = await session.execute(stmt)
    return result.scalar_one()


async def store_product_images(
    session: AsyncSession,
    product: Product,
    image_urls: List[str],
) -> None:
    """Download, deduplicate, classify, and store images for a product."""
    async with httpx.AsyncClient(timeout=20) as client:
        for idx, img_url in enumerate(image_urls):
            try:
                resp = await client.get(img_url)
                resp.raise_for_status()
                image_bytes = resp.content
            except Exception as exc:
                logger.warning("Could not download image %s: %s", img_url, exc)
                continue

            phash = compute_hash(image_bytes)
            duplicate = await find_duplicate(session, phash)
            if duplicate:
                logger.debug("Duplicate image skipped for product %s", product.id)
                continue

            try:
                category = classify_image(image_bytes)
                if product.category is None or product.category == "unknown":
                    product.category = category
            except Exception as exc:
                logger.warning("CLIP classification failed: %s", exc)

            stored_url = upload_image(image_bytes, product.retailer, str(product.id), idx)

            session.add(
                ProductImage(
                    product_id=product.id,
                    image_url=stored_url,
                    perceptual_hash=phash,
                    is_primary=(idx == 0),
                )
            )

    await session.flush()


async def get_products(session: AsyncSession, limit: int = 20, offset: int = 0) -> List[Product]:
    result = await session.execute(select(Product).offset(offset).limit(limit))
    return result.scalars().all()


async def get_product_by_id(session: AsyncSession, product_id: UUID) -> Optional[Product]:
    result = await session.execute(select(Product).where(Product.id == product_id))
    return result.scalar_one_or_none()


async def search_products(session: AsyncSession, query: str, limit: int = 20) -> List[Product]:
    result = await session.execute(
        select(Product)
        .where(Product.name.ilike(f"%{query}%") | Product.category.ilike(f"%{query}%"))
        .limit(limit)
    )
    return result.scalars().all()


async def get_products_by_category(session: AsyncSession, category: str, limit: int = 20, offset: int = 0) -> List[Product]:
    result = await session.execute(
        select(Product).where(Product.category == category).offset(offset).limit(limit)
    )
    return result.scalars().all()
