from __future__ import annotations

from pathlib import Path
from typing import Any

from app.vision.color_analysis import analyze_colors
from app.vision.preprocessing import create_thumbnail, open_image


def analyze_image(image_path: str | Path) -> dict[str, Any]:
    img = open_image(image_path)
    thumb = create_thumbnail(img)
    result = analyze_colors(thumb)
    return {
        "dominant_colors": result.get("dominant_colors", []),
    }
