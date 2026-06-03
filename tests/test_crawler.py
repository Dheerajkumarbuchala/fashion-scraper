import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from scraper.parser import parse_product_page, ProductData


def test_parse_product_page_basic():
    html = """
    <html><body>
      <h1>Classic T-Shirt</h1>
      <span data-testid="full-price">$29.99</span>
    </body></html>
    """
    result = parse_product_page(html, "https://www.gap.com/products/classic-t-shirt")
    assert result.name == "Classic T-Shirt"
    assert result.price == 29.99
    assert result.product_url == "https://www.gap.com/products/classic-t-shirt"


def test_parse_product_page_unknown_name():
    html = "<html><body></body></html>"
    result = parse_product_page(html, "https://www.gap.com/products/something")
    assert result.name == "Unknown"
    assert result.price is None


def test_parse_product_page_colors():
    html = """
    <html><body>
      <h1>Jeans</h1>
      <button data-testid="color-swatch-1" aria-label="Indigo Blue"></button>
      <button data-testid="color-swatch-2" aria-label="Black"></button>
    </body></html>
    """
    result = parse_product_page(html, "https://www.gap.com/products/jeans")
    assert "Indigo Blue" in result.colors
    assert "Black" in result.colors
