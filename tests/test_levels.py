"""Tests for cc_eval.levels — level auto-detection."""

from cc_eval.levels import detect_level


class TestDetectLevel:
    def test_small_model_basic(self):
        assert detect_level("Qwen/Qwen3.5-0.8B") == "basic"

    def test_1b_model_basic(self):
        assert detect_level("model-1b") == "basic"

    def test_05b_model_basic(self):
        assert detect_level("tiny-0.5b") == "basic"

    def test_7b_model_intermediate(self):
        assert detect_level("llama-7b") == "intermediate"

    def test_8b_model_intermediate(self):
        assert detect_level("mistral-8b") == "intermediate"

    def test_13b_model_intermediate(self):
        assert detect_level("model-13b") == "intermediate"

    def test_32b_model_expert(self):
        assert detect_level("llama-32b") == "expert"

    def test_70b_model_expert(self):
        assert detect_level("llama-70b") == "expert"

    def test_gpt4_expert(self):
        assert detect_level("gpt-4o") == "expert"

    def test_claude3_expert(self):
        assert detect_level("claude-3-opus") == "expert"

    def test_gemini_pro_expert(self):
        assert detect_level("gemini-pro") == "expert"

    def test_gpt35_intermediate(self):
        assert detect_level("gpt-3.5-turbo") == "intermediate"

    def test_unknown_model_intermediate(self):
        assert detect_level("some-random-model") == "intermediate"

    def test_case_insensitive(self):
        assert detect_level("LLAMA-7B") == "intermediate"

    def test_mixed_case_gpt4(self):
        assert detect_level("GPT-4-Turbo") == "expert"
