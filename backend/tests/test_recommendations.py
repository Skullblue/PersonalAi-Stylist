from __future__ import annotations

from app.recommendations.color_harmony import color_compatibility, outfits_color_harmony
from app.recommendations.scoring import _score_occasion, _score_season


class TestColorHarmony:
    def test_neutral_with_anything(self) -> None:
        assert color_compatibility("Black", "Red") == 0.85
        assert color_compatibility("White", "Navy") == 0.85
        assert color_compatibility("Grey", "Green") == 0.85

    def test_same_color_family(self) -> None:
        c = color_compatibility("Red", "Pink")
        assert c == 0.9

    def test_complementary(self) -> None:
        c = color_compatibility("Red", "Teal")
        assert c == 0.8

    def test_adjacent(self) -> None:
        c = color_compatibility("Blue", "Green")
        assert c >= 0.4

    def test_unknown_colors_default(self) -> None:
        c = color_compatibility("NeonFlubber", "UltraViolet")
        assert c == 0.5

    def test_outfits_color_harmony_single(self) -> None:
        assert outfits_color_harmony(["Red"]) == 1.0

    def test_outfits_color_harmony_pair(self) -> None:
        h = outfits_color_harmony(["Black", "White"])
        assert h == 0.85

    def test_outfits_color_harmony_multiple(self) -> None:
        h = outfits_color_harmony(["Black", "White", "Red"])
        assert 0.0 < h <= 1.0


class TestScoring:
    def test_season_match_exact(self) -> None:
        assert _score_season("Summer", "Summer") == 1.0

    def test_season_match_all_season(self) -> None:
        assert _score_season("All-Season", "Summer") == 1.0

    def test_season_match_no_request(self) -> None:
        assert _score_season("Summer", "") == 1.0

    def test_season_match_mismatch(self) -> None:
        assert _score_season("Summer", "Winter") == 0.2

    def test_occasion_match_exact(self) -> None:
        assert _score_occasion("Casual", "Casual") == 1.0

    def test_occasion_match_compatible(self) -> None:
        assert _score_occasion("Casual", "Semi-Formal") == 0.6

    def test_occasion_match_incompatible(self) -> None:
        assert _score_occasion("Formal", "Casual") == 0.0

    def test_occasion_match_no_request(self) -> None:
        assert _score_occasion("Casual", "") == 1.0
