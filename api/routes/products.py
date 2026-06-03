from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query

from api.schemas import ProductList, ProductOut, ScrapeResponse
from storage.crud import (
    get_product_by_id,
    get_products,
    get_products_by_category,
    search_products,
)
from storage.db import get_session

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=ProductList)
async def list_products(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    async with get_session() as session:
        items = await get_products(session, limit=limit, offset=offset)
    return ProductList(total=len(items), limit=limit, offset=offset, items=items)


@router.get("/search", response_model=ProductList)
async def search(q: str = Query(..., min_length=1), limit: int = Query(20, ge=1, le=100)):
    async with get_session() as session:
        items = await search_products(session, query=q, limit=limit)
    return ProductList(total=len(items), limit=limit, offset=0, items=items)


@router.get("/category/{category}", response_model=ProductList)
async def by_category(
    category: str,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    async with get_session() as session:
        items = await get_products_by_category(session, category=category, limit=limit, offset=offset)
    return ProductList(total=len(items), limit=limit, offset=offset, items=items)


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(product_id: UUID):
    async with get_session() as session:
        product = await get_product_by_id(session, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
