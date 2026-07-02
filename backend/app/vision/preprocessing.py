from __future__ import annotations

from pathlib import Path

from PIL import Image

_THUMBNAIL_SIZE = (300, 300)


def open_image(path: str | Path) -> Image.Image:
    return Image.open(path).convert("RGB")


def create_thumbnail(image: Image.Image, size: tuple[int, int] = _THUMBNAIL_SIZE) -> Image.Image:
    thumb = image.copy()
    thumb.thumbnail(size, Image.Resampling.LANCZOS)
    return thumb
