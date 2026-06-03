import pytest
from unittest.mock import MagicMock, patch
import torch


def test_classify_image_returns_label():
    """classify_image returns a known label or 'unknown'."""
    VALID_LABELS = {
        "shirt", "pants", "shorts", "dress", "jacket",
        "skirt", "sweater", "jeans", "coat", "suit", "unknown"
    }

    # Mock the CLIP model to avoid loading it in tests
    mock_features = torch.zeros(1, 512)
    mock_probs = torch.tensor([[0.8] + [0.02] * 9])  # high confidence on first label

    with patch("classifier.clip_tagger._load_model") as mock_load:
        mock_model = MagicMock()
        mock_preprocess = MagicMock()
        mock_text_features = torch.zeros(10, 512)

        mock_model.encode_image.return_value = mock_features
        mock_preprocess.return_value = torch.zeros(1, 3, 224, 224)
        mock_load.return_value = (mock_model, mock_preprocess, mock_text_features, "cpu")

        from classifier.clip_tagger import classify_image
        import io
        from PIL import Image

        img = Image.new("RGB", (64, 64), color=(128, 128, 128))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        result = classify_image(buf.getvalue())

    assert result in VALID_LABELS


def test_compute_hash_returns_string():
    from classifier.deduplicator import compute_hash
    import io
    from PIL import Image

    img = Image.new("RGB", (64, 64), color=(100, 100, 100))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    h = compute_hash(buf.getvalue())
    assert isinstance(h, str)
    assert len(h) > 0
