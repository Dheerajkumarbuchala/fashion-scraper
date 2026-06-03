import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, ForeignKey, Numeric, String, Text, Timestamp
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    retailer = Column(String(50), nullable=False)
    name = Column(Text, nullable=False)
    category = Column(String(50))
    price = Column(Numeric(10, 2))
    colors = Column(JSONB, default=list)
    sizes = Column(JSONB, default=list)
    product_url = Column(Text, unique=True, nullable=False)
    scraped_at = Column(Timestamp(timezone=True), server_default=func.now())
    updated_at = Column(Timestamp(timezone=True), server_default=func.now(), onupdate=func.now())

    images = relationship("ProductImage", back_populates="product", cascade="all, delete-orphan")


class ProductImage(Base):
    __tablename__ = "product_images"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    image_url = Column(Text, nullable=False)
    perceptual_hash = Column(String(64))
    is_primary = Column(Boolean, default=False)
    created_at = Column(Timestamp(timezone=True), server_default=func.now())

    product = relationship("Product", back_populates="images")
