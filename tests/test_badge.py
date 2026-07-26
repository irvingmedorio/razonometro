"""Tests for cc_eval.badge — SVG badge generation."""

from cc_eval.badge import generate_badge, get_color


class TestGetColor:
    def test_certified_green(self):
        assert get_color(98) == "#4ADE80"
        assert get_color(100) == "#4ADE80"

    def test_recommended_gold(self):
        assert get_color(95) == "#C9A227"
        assert get_color(97) == "#C9A227"

    def test_conformant_blue(self):
        assert get_color(90) == "#5B8DB8"
        assert get_color(94) == "#5B8DB8"

    def test_not_conformant_red(self):
        assert get_color(50) == "#9F1239"
        assert get_color(0) == "#9F1239"


class TestGenerateBadge:
    def test_creates_svg_file(self, sample_report, tmp_path):
        out = tmp_path / "badge.svg"
        generate_badge(sample_report, output_path=str(out))
        assert out.exists()
        content = out.read_text()
        assert "<svg" in content
        assert "CC Recommended" in content

    def test_svg_contains_score(self, sample_report, tmp_path):
        out = tmp_path / "badge.svg"
        generate_badge(sample_report, output_path=str(out))
        content = out.read_text()
        assert "95.0/100" in content

    def test_svg_contains_color(self, sample_report, tmp_path):
        out = tmp_path / "badge.svg"
        generate_badge(sample_report, output_path=str(out))
        content = out.read_text()
        assert "#C9A227" in content  # gold for 95
