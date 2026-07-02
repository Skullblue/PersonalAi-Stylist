from __future__ import annotations

from pathlib import Path

import pytest
from app.vision.color_analysis import extract_dominant_colors
from app.vision.pipeline import analyze_image
from app.vision.preprocessing import create_thumbnail, open_image
from PIL import Image

_TEST_DIR = Path(__file__).parent
_FIXTURE_DIR = _TEST_DIR / "fixtures"


@pytest.fixture(scope="session")
def test_image_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("images") / "test.png"
    img = Image.new("RGB", (100, 100), color=(255, 0, 0))
    img.save(path)
    return path


class TestPreprocessing:
    def test_open_image(self, test_image_path: Path) -> None:
        img = open_image(test_image_path)
        assert img.mode == "RGB"
        assert img.size == (100, 100)

    def test_create_thumbnail(self, test_image_path: Path) -> None:
        img = open_image(test_image_path)
        thumb = create_thumbnail(img)
        assert thumb.size[0] <= 300
        assert thumb.size[1] <= 300
        assert thumb.mode == "RGB"


class TestColorAnalysis:
    def test_extract_dominant_colors_red(self, test_image_path: Path) -> None:
        img = open_image(test_image_path)
        colors = extract_dominant_colors(img, max_colors=3)
        assert len(colors) >= 1
        assert colors[0]["hex"] == "#ff0000"
        assert colors[0]["rgb"] == [255, 0, 0]
        assert "percentage" in colors[0]

    def test_extract_dominant_colors_empty_palette(self) -> None:
        img = Image.new("RGB", (10, 10), color=(0, 0, 0))
        colors = extract_dominant_colors(img, max_colors=5)
        assert len(colors) >= 1

    def test_analyze_colors_structure(self, test_image_path: Path) -> None:
        result = analyze_image(test_image_path)
        assert "dominant_colors" in result
        assert len(result["dominant_colors"]) >= 1
        first = result["dominant_colors"][0]
        assert "hex" in first
        assert "rgb" in first
        assert "percentage" in first


class TestPipeline:
    def test_analyze_image_returns_dict(self, test_image_path: Path) -> None:
        result = analyze_image(test_image_path)
        assert isinstance(result, dict)
        assert "dominant_colors" in result

    def test_analyze_image_nonexistent_path(self) -> None:
        with pytest.raises(FileNotFoundError):
            analyze_image("/nonexistent/image.jpg")
