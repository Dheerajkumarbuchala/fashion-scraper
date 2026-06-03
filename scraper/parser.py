import re
from dataclasses import dataclass, field
from typing import List, Optional

from bs4 import BeautifulSoup


@dataclass
class ProductData:
    name: str
    product_url: str
    retailer: str = "gap"
    price: Optional[float] = None
    colors: List[str] = field(default_factory=list)
    sizes: List[str] = field(default_factory=list)
    image_urls: List[str] = field(default_factory=list)


def parse_product_page(html: str, product_url: str) -> ProductData:
    """Extract product details from a GAP product page HTML string."""
    soup = BeautifulSoup(html, "html.parser")

    name = _extract_name(soup)
    price = _extract_price(soup)
    colors = _extract_colors(soup)
    sizes = _extract_sizes(soup)
    image_urls = _extract_images(soup)

    return ProductData(
        name=name,
        product_url=product_url,
        price=price,
        colors=colors,
        sizes=sizes,
        image_urls=image_urls,
    )


def _extract_name(soup: BeautifulSoup) -> str:
    tag = soup.find("h1", {"data-testid": "product-name"}) or soup.find("h1")
    return tag.get_text(strip=True) if tag else "Unknown"


def _extract_price(soup: BeautifulSoup) -> Optional[float]:
    tag = (
        soup.find("span", {"data-testid": "sale-price"})
        or soup.find("span", {"data-testid": "full-price"})
        or soup.find("span", class_=re.compile(r"price", re.I))
    )
    if not tag:
        return None
    text = tag.get_text(strip=True).replace("$", "").replace(",", "").strip()
    try:
        return float(re.search(r"[\d.]+", text).group())
    except (AttributeError, ValueError):
        return None


def _extract_colors(soup: BeautifulSoup) -> List[str]:
    swatches = soup.find_all("button", {"data-testid": re.compile(r"color-swatch", re.I)})
    colors = [s.get("aria-label", "").strip() for s in swatches if s.get("aria-label")]
    if not colors:
        # fallback: look for color text near a label
        label = soup.find(string=re.compile(r"color", re.I))
        if label and label.parent:
            sibling = label.parent.find_next_sibling()
            if sibling:
                colors = [sibling.get_text(strip=True)]
    return colors


def _extract_sizes(soup: BeautifulSoup) -> List[str]:
    size_buttons = soup.find_all("button", {"data-testid": re.compile(r"size", re.I)})
    sizes = [b.get_text(strip=True) for b in size_buttons if b.get_text(strip=True)]
    if not sizes:
        size_select = soup.find("select", {"data-testid": re.compile(r"size", re.I)})
        if size_select:
            sizes = [opt.get_text(strip=True) for opt in size_select.find_all("option") if opt.get_text(strip=True)]
    return sizes


def _extract_images(soup: BeautifulSoup) -> List[str]:
    urls = []
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or ""
        if src and ("product" in src.lower() or "gap" in src.lower()):
            # Prefer high-res by replacing size tokens
            src = re.sub(r"_\d+x\d+", "_800x800", src)
            if src not in urls:
                urls.append(src)
    return urls
