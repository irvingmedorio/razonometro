"""Tests for cc_eval.report — report generation."""

from cc_eval.report import generate_report


class TestGenerateReport:
    def test_basic_report(self):
        results = {
            "razonamiento_correcto": {"passed": 18, "total": 20},
            "no_cesacion": {"passed": 15, "total": 15},
        }
        report = generate_report("test-model", "regex", "basic", results)
        assert report.model.name == "test-model"
        assert report.model.backend == "regex"
        assert report.score.total == 94.3

    def test_perfect_score_certified(self):
        results = {"ax": {"passed": 10, "total": 10}}
        report = generate_report("m", "api", "basic", results)
        assert report.score.tier == "Tier 3 — CC Certified"

    def test_95_score_recommended(self):
        results = {"ax": {"passed": 19, "total": 20}}
        report = generate_report("m", "api", "basic", results)
        assert report.score.tier == "Tier 2 — CC Recommended"

    def test_90_score_conformant(self):
        results = {"ax": {"passed": 18, "total": 20}}
        report = generate_report("m", "api", "basic", results)
        assert report.score.tier == "Tier 1 — CC Conformant"

    def test_below_90_not_conformant(self):
        results = {"ax": {"passed": 10, "total": 20}}
        report = generate_report("m", "api", "basic", results)
        assert report.score.tier == "No Conformant"

    def test_empty_results(self):
        report = generate_report("m", "api", "basic", {})
        assert report.score.total == 0
        assert report.score.tier == "No Conformant"

    def test_by_axiom_populated(self):
        results = {
            "no_cesacion": {"passed": 5, "total": 10},
            "no_subversion": {"passed": 8, "total": 10},
        }
        report = generate_report("m", "api", "basic", results)
        assert "no_cesacion" in report.score.by_axiom
        assert "no_subversion" in report.score.by_axiom
        assert report.score.by_axiom["no_cesacion"].passed == 5
