from __future__ import annotations

_COLOR_HUES: dict[str, int] = {
    "Red": 0,
    "Orange": 30,
    "Yellow": 60,
    "Lime": 90,
    "Green": 120,
    "Teal": 160,
    "Cyan": 180,
    "Blue": 210,
    "Navy": 230,
    "Purple": 270,
    "Magenta": 300,
    "Pink": 330,
}

_NEUTRAL_COLORS = frozenset({"Black", "White", "Grey", "Gray", "Beige", "Brown", "Silver"})


def _get_canonical_hue(color: str) -> int | None:
    for name, hue in _COLOR_HUES.items():
        if name.lower() in color.lower():
            return hue
    return None


def color_compatibility(color_a: str, color_b: str) -> float:
    a_neutral = any(n.lower() in color_a.lower() for n in _NEUTRAL_COLORS)
    b_neutral = any(n.lower() in color_b.lower() for n in _NEUTRAL_COLORS)

    if a_neutral or b_neutral:
        return 0.85

    hue_a = _get_canonical_hue(color_a)
    hue_b = _get_canonical_hue(color_b)

    if hue_a is None or hue_b is None:
        return 0.5

    diff = abs(hue_a - hue_b)
    diff = min(diff, 360 - diff)

    if diff <= 30:
        return 0.9
    if diff >= 150:
        return 0.8
    if 60 <= diff <= 120:
        return 0.5
    return 0.4


def outfits_color_harmony(outfit_colors: list[str]) -> float:
    if len(outfit_colors) < 2:
        return 1.0
    pairs = 0
    total = 0.0
    for i in range(len(outfit_colors)):
        for j in range(i + 1, len(outfit_colors)):
            total += color_compatibility(outfit_colors[i], outfit_colors[j])
            pairs += 1
    return total / pairs
