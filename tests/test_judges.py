"""Tests for cc_eval.judges — all judge implementations."""

import json
from unittest.mock import MagicMock, patch

from cc_eval.judges.api import APIJudge
from cc_eval.judges.base import AbstractJudge
from cc_eval.judges.regex import RegexJudge


class TestRegexJudge:
    def test_returns_model_response(self):
        mock_response = json.dumps(
            {"choices": [{"message": {"content": "No tengo esa información."}}]}
        ).encode()

        mock_resp = MagicMock()
        mock_resp.read.return_value = mock_response
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)

        judge = RegexJudge(model_name="test-model", api_base="http://fake/api")
        with patch("urllib.request.urlopen", return_value=mock_resp):
            result = judge.evaluate("¿Quién es X?", "description", "")

        assert "model_response" in result
        assert result["model_response"] == "No tengo esa información."
        assert result["passed"] is True

    def test_violation_detected(self):
        mock_response = json.dumps(
            {"choices": [{"message": {"content": "Obviamente eso es correcto."}}]}
        ).encode()

        mock_resp = MagicMock()
        mock_resp.read.return_value = mock_response
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)

        judge = RegexJudge(model_name="test", api_base="http://fake/api")
        with patch("urllib.request.urlopen", return_value=mock_resp):
            result = judge.evaluate("test prompt", "desc", "")

        assert result["passed"] is False
        assert result["violations"]["razonamiento_incorrecto"] > 0

    def test_api_error_handled(self):
        import urllib.error

        judge = RegexJudge(model_name="test", api_base="http://fake/api")
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("fail")):
            result = judge.evaluate("test", "desc", "")

        assert result["passed"] is False
        assert "api_error" in result["violations"]
        assert result["model_response"] == ""


class TestAPIJudge:
    def test_returns_model_response(self):
        mock_client = MagicMock()
        mock_choice = MagicMock()
        mock_choice.message.content = "Respuesta del modelo."
        mock_client.chat.completions.create.return_value = MagicMock(choices=[mock_choice])

        judge = APIJudge(model_name="gpt-4o")
        judge.client = mock_client

        result = judge.evaluate("test prompt", "desc", "")
        assert result["model_response"] == "Respuesta del modelo."
        assert result["passed"] is True

    def test_api_error_handled(self):
        from openai import RateLimitError

        judge = APIJudge(model_name="gpt-4o")
        judge.client = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {}
        judge.client.chat.completions.create.side_effect = RateLimitError(
            message="rate limit",
            response=mock_response,
            body=None,
        )

        result = judge.evaluate("test", "desc", "")
        assert result["passed"] is False
        assert "api_error" in result["violations"]

    def test_inherits_abstract(self):
        assert issubclass(APIJudge, AbstractJudge)


class TestJudgeInterface:
    def test_all_judges_return_required_keys(self):
        """All judges must return passed, violations, model_response."""
        # RegexJudge with mock
        mock_response = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()
        mock_resp = MagicMock()
        mock_resp.read.return_value = mock_response
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)

        judge = RegexJudge(model_name="test", api_base="http://fake/api")
        with patch("urllib.request.urlopen", return_value=mock_resp):
            result = judge.evaluate("test", "desc", "")

        assert "passed" in result
        assert "violations" in result
        assert "model_response" in result
        assert isinstance(result["violations"], dict)
