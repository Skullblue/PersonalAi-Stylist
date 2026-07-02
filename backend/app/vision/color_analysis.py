from __future__ import annotations

from collections import Counter

from PIL import Image

_MAX_COLORS = 5
_QUANTIZE_COLORS = 32


def extract_dominant_colors(
    image: Image.Image, max_colors: int = _MAX_COLORS
) -> list[dict[str, object]]:
    thumb = image.copy()
    thumb = thumb.quantize(colors=_QUANTIZE_COLORS, method=Image.Quantize.MEDIANCUT)
    palette = thumb.getpalette()
    if palette is None:
        return []

    pixel_counts: Counter[int] = Counter()
    for pixel in list(thumb.getdata()):
        pixel_counts[pixel] += 1

    total_pixels = sum(pixel_counts.values())
    most_common = pixel_counts.most_common(max_colors)

    result = []
    for index, count in most_common:
        offset = index * 3
        r, g, b = palette[offset : offset + 3]
        hex_color = f"#{r:02x}{g:02x}{b:02x}"
        result.append(
            {
                "hex": hex_color,
                "rgb": [r, g, b],
                "percentage": round(count / total_pixels * 100, 1),
            }
        )
    return result


def analyze_colors(image: Image.Image) -> dict[str, object]:
    dominant = extract_dominant_colors(image)
    return {"dominant_colors": dominant}
