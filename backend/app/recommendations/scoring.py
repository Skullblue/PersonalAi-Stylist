from __future__ import annotations

from app.models.preference_weight import PreferenceWeight
from app.models.user_profile import UserProfile
from app.models.wardrobe_item import ConditionStatus, WardrobeItem
from app.recommendations.color_harmony import outfits_color_harmony

_FACTOR_WEIGHTS: dict[str, float] = {
    "season_match": 0.20,
    "occasion_match": 0.20,
    "color_avoidance": 0.05,
    "favorite_level": 0.10,
    "condition": 0.10,
    "color_harmony": 0.10,
    "repeat_avoidance": 0.15,
    "style_preference": 0.10,
}


def _load_weights(
    preference_weights: list[PreferenceWeight],
) -> dict[str, float]:
    weights = dict(_FACTOR_WEIGHTS)
    for pw in preference_weights:
        weights[pw.factor_name] = float(pw.weight_value)
    total = sum(weights.values())
    if total > 0:
        for k in weights:
            weights[k] /= total
    return weights


def score_item(
    item: WardrobeItem,
    context: dict[str, str] | None = None,
    profile: UserProfile | None = None,
    recent_item_ids: set[int] | None = None,
    preference_weights: dict[str, float] | None = None,
) -> dict[str, float]:
    context = context or {}
    recent_item_ids = recent_item_ids or set()
    weights = preference_weights or dict(_FACTOR_WEIGHTS)
    scores: dict[str, float] = {}

    season = context.get("season", "")
    scores["season_match"] = _score_season(item.season, season)

    occasion = context.get("occasion", "")
    scores["occasion_match"] = _score_occasion(item.occasion, occasion)

    scores["color_avoidance"] = _score_color_avoidance(item.color, profile)

    scores["favorite_level"] = (item.favorite_level or 0) / 5.0

    scores["condition"] = _score_condition(item.condition_status)

    scores["repeat_avoidance"] = 0.0 if item.id in recent_item_ids else 1.0

    scores["style_preference"] = _score_style_preference(item, profile)

    weighted = sum(scores[k] * weights.get(k, 0.0) for k in scores)
    scores["_total"] = weighted
    return scores


def score_outfit(
    items: list[WardrobeItem],
    context: dict[str, str] | None = None,
    profile: UserProfile | None = None,
    recent_item_ids: set[int] | None = None,
    preference_weights: dict[str, float] | None = None,
) -> dict[str, float]:
    context = context or {}
    recent_item_ids = recent_item_ids or set()
    weights = preference_weights or dict(_FACTOR_WEIGHTS)
    scores: dict[str, float] = {}

    item_scores = [score_item(it, context, profile, recent_item_ids, weights) for it in items]

    scores["avg_item_score"] = (
        sum(s["_total"] for s in item_scores) / len(item_scores) if item_scores else 0.0
    )

    colors = [it.color for it in items]
    scores["color_harmony"] = outfits_color_harmony(colors)

    total = scores["avg_item_score"] * 0.7 + scores["color_harmony"] * 0.3
    scores["_total"] = total
    return scores


def _score_season(item_season: str, requested_season: str) -> float:
    if not requested_season:
        return 1.0
    if item_season == "All-Season":
        return 1.0
    return 1.0 if item_season.lower() == requested_season.lower() else 0.2


def _score_occasion(item_occasion: str, requested_occasion: str) -> float:
    if not requested_occasion:
        return 1.0
    if item_occasion.lower() == requested_occasion.lower():
        return 1.0
    casual_to_formal = {
        "casual": ["semi-formal", "smart casual"],
        "smart casual": ["casual", "semi-formal", "formal"],
        "semi-formal": ["smart casual", "formal"],
        "formal": ["semi-formal"],
    }
    item_lower = item_occasion.lower()
    requested_lower = requested_occasion.lower()
    if requested_lower in casual_to_formal.get(item_lower, []):
        return 0.6
    return 0.0


def _score_color_avoidance(item_color: str, profile: UserProfile | None) -> float:
    if profile is None or not profile.colors_to_avoid:
        return 1.0
    item_lower = item_color.lower()
    for avoided in profile.colors_to_avoid:
        if avoided.lower() in item_lower or item_lower in avoided.lower():
            return 0.0
    return 1.0


def _score_condition(condition: ConditionStatus) -> float:
    return {
        ConditionStatus.CLEAN: 1.0,
        ConditionStatus.IN_LAUNDRY: 0.2,
        ConditionStatus.NEEDS_REPAIR: 0.3,
        ConditionStatus.DONATED_REMOVED: 0.0,
    }.get(condition, 0.5)


def _score_style_preference(item: WardrobeItem, profile: UserProfile | None) -> float:
    if profile is None or not profile.style_preferences:
        return 0.7
    prefs = profile.style_preferences
    matches = 0
    total = 0

    if "fit" in prefs and item.fit:
        total += 1
        if prefs["fit"] == item.fit:
            matches += 1

    if "style" in prefs and item.style:
        total += 1
        if prefs["style"] == item.style:
            matches += 1

    if "pattern" in prefs and item.pattern:
        total += 1
        if prefs["pattern"] == item.pattern:
            matches += 1

    if "fabric" in prefs and item.fabric:
        total += 1
        if prefs["fabric"] == item.fabric:
            matches += 1

    if total == 0:
        return 0.7
    return matches / total
