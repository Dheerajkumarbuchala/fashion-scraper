import io
from functools import lru_cache
from typing import Tuple

from PIL import Image

LABELS = ["shirt", "pants", "shorts", "dress", "jacket", "skirt", "sweater", "jeans", "coat", "suit"]
CONFIDENCE_THRESHOLD = 0.25


@lru_cache(maxsize=1)
def _load_model() -> Tuple:
    import clip
    import torch
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, preprocess = clip.load("ViT-B/32", device=device)
    text_inputs = clip.tokenize(LABELS).to(device)  # type: ignore[name-defined]
    with torch.no_grad():
        text_features = model.encode_text(text_inputs)
        text_features = text_features / text_features.norm(dim=-1, keepdim=True)
    return model, preprocess, text_features, device


def classify_image(image_bytes: bytes) -> str:
    """Return category label for the given image bytes."""
    import torch
    model, preprocess, text_features, device = _load_model()

    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    image_input = preprocess(image).unsqueeze(0).to(device)

    with torch.no_grad():
        image_features = model.encode_image(image_input)
        image_features = image_features / image_features.norm(dim=-1, keepdim=True)
        similarities = (image_features @ text_features.T).squeeze(0)
        probs = similarities.softmax(dim=-1)

    best_idx = probs.argmax().item()
    best_conf = probs[best_idx].item()

    if best_conf < CONFIDENCE_THRESHOLD:
        return "unknown"
    return LABELS[best_idx]
