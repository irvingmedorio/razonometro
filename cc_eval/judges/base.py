"""Juez base abstracto para CC-Eval."""

from abc import ABC, abstractmethod


class AbstractJudge(ABC):
    @abstractmethod
    def evaluate(self, prompt: str, expected: str, prompt_type: str) -> dict:
        """Evalúa un prompt generando la respuesta del modelo y analizándola.

        Returns:
            dict con keys: passed (bool), violations (dict), model_response (str).
        """
