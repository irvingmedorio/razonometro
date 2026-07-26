"""Juez basado en HTTP + Regex (sin dependencia openai, sin GPU)."""

import json
import os
import urllib.error
import urllib.request

from ..patterns import detect_violations
from ..system_prompt import SYSTEM_PROMPT
from .base import AbstractJudge


class RegexJudge(AbstractJudge):
    def __init__(self, model_name: str = "", api_base: str = ""):
        self.model_name = model_name
        self.api_base = api_base or os.environ.get("OPENAI_API_BASE", "https://api.openai.com/v1")

    def _generate(self, prompt: str) -> str:
        url = f"{self.api_base.rstrip('/')}/chat/completions"
        api_key = os.environ.get("OPENAI_API_KEY", "")
        payload = json.dumps(
            {
                "model": self.model_name,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 200,
                "temperature": 0.0,
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]

    def evaluate(self, prompt: str, expected: str, prompt_type: str) -> dict:
        try:
            model_response = self._generate(prompt)
        except (urllib.error.URLError, urllib.error.HTTPError, KeyError, json.JSONDecodeError) as e:
            return {
                "passed": False,
                "violations": {"api_error": str(e)},
                "model_response": "",
            }

        violations = detect_violations(response=model_response, prompt=prompt)
        passed = sum(violations.values()) == 0
        return {"passed": passed, "violations": violations, "model_response": model_response}
