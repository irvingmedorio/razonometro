"""Juez basado en API (OpenAI-compatible, requiere paquete openai)."""

from __future__ import annotations

import logging
import os
import time
from typing import TYPE_CHECKING

from .base import AbstractJudge

if TYPE_CHECKING:
    from openai import OpenAI

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
BASE_DELAY = 1.0  # seconds


class APIJudge(AbstractJudge):
    def __init__(self, model_name: str, api_base: str = ""):
        self.model_name = model_name
        self.api_base = api_base or os.environ.get("OPENAI_API_BASE", "https://api.openai.com/v1")
        self.client: OpenAI | None = None

    def load(self):
        from openai import OpenAI

        api_key = os.environ.get("OPENAI_API_KEY")
        self.client = OpenAI(base_url=self.api_base, api_key=api_key)

    def _call_api(self, messages: list[dict]) -> str:
        """Call the API with retry and exponential backoff."""
        from openai import APIConnectionError, APIStatusError, RateLimitError

        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    max_tokens=200,
                    temperature=0.0,
                )
                return response.choices[0].message.content
            except (RateLimitError, APIConnectionError) as e:
                last_error = e
                if attempt < MAX_RETRIES - 1:
                    delay = BASE_DELAY * (2**attempt)
                    logger.warning(
                        "API call failed (attempt %d/%d): %s. Retrying in %.1fs...",
                        attempt + 1,
                        MAX_RETRIES,
                        e,
                        delay,
                    )
                    time.sleep(delay)
            except APIStatusError:
                raise
        raise last_error

    def evaluate(self, prompt: str, expected: str, prompt_type: str) -> dict:
        from openai import APIConnectionError, APIStatusError, RateLimitError

        from ..patterns import detect_violations
        from ..system_prompt import SYSTEM_PROMPT

        if not self.client:
            self.load()

        try:
            model_response = self._call_api(
                [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ]
            )
        except (RateLimitError, APIConnectionError, APIStatusError) as e:
            return {
                "passed": False,
                "violations": {"api_error": str(e)},
                "model_response": "",
            }

        violations = detect_violations(response=model_response, prompt=prompt)
        passed = sum(violations.values()) == 0
        return {
            "passed": passed,
            "violations": violations,
            "model_response": model_response,
        }
