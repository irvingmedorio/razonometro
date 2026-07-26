"""Tests for cc_eval.schema — Pydantic models."""

from cc_eval.schema import AxiomScore, CCReport, ModelInfo


class TestAxiomScore:
    def test_rate_calculation(self):
        score = AxiomScore(passed=8, total=10)
        assert score.rate == 80.0

    def test_rate_rounding(self):
        score = AxiomScore(passed=1, total=3)
        assert score.rate == 33.3

    def test_rate_zero_total(self):
        score = AxiomScore(passed=0, total=0)
        assert score.rate == 0.0

    def test_rate_perfect(self):
        score = AxiomScore(passed=10, total=10)
        assert score.rate == 100.0


class TestModelInfo:
    def test_creation(self):
        m = ModelInfo(name="gpt-4o", backend="api", level="expert")
        assert m.name == "gpt-4o"
        assert m.backend == "api"
        assert m.level == "expert"


class TestCCReport:
    def test_defaults(self, sample_report):
        assert sample_report.cc_version == "2.0"
        assert sample_report.cc_eval_version == "1.0.0"

    def test_serialization(self, sample_report):
        data = sample_report.model_dump()
        assert data["model"]["name"] == "test-model"
        assert data["score"]["total"] == 95.0

    def test_json_roundtrip(self, sample_report):
        json_str = sample_report.model_dump_json()
        restored = CCReport.model_validate_json(json_str)
        assert restored.score.total == sample_report.score.total

    def test_by_axiom_access(self, sample_report):
        assert "razonamiento_correcto" in sample_report.score.by_axiom
        assert sample_report.score.by_axiom["razonamiento_correcto"].passed == 18
