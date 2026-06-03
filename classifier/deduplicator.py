import io
from typing import Optional

import imagehash
from PIL import Image
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from storage.models import ProductImage

HAMMING_THRESHOLD = 8


def compute_hash(image_bytes: bytes) -> str:
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    return str(imagehash.phash(image))


async def find_duplicate(session: AsyncSession, phash: str) -> Optional[ProductImage]:
    """Return an existing ProductImage if one with a similar hash exists, else None."""
    result = await session.execute(select(ProductImage).where(ProductImage.perceptual_hash.isnot(None)))
    existing = result.scalars().all()

    new_hash = imagehash.hex_to_hash(phash)
    for img in existing:
        try:
            existing_hash = imagehash.hex_to_hash(img.perceptual_hash)
            if (new_hash - existing_hash) <= HAMMING_THRESHOLD:
                return img
        except Exception:
            continue
    return None
