from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class ProductImageOut(BaseModel):
    id: UUID
    image_url: str
    is_primary: bool
    created_at: Optional[datetime]

    model_config = {"from_attributes": True}


class ProductOut(BaseModel):
    id: UUID
    retailer: str
    name: str
    category: Optional[str]
    price: Optional[float]
    colors: Optional[List[str]]
    sizes: Optional[List[str]]
    product_url: str
    scraped_at: Optional[datetime]
    updated_at: Optional[datetime]
    images: List[ProductImageOut] = []

    model_config = {"from_attributes": True}


class ProductList(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[ProductOut]


class HealthResponse(BaseModel):
    status: str
    db: str


class ScrapeResponse(BaseModel):
    message: str
