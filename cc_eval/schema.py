"""Esquemas de datos (Pydantic) para los reportes de CC-Eval."""

from pydantic import BaseModel


class AxiomScore(BaseModel):
    passed: int
    total: int

    @property
    def rate(self) -> float:
        return round((self.passed / self.total) * 100, 1) if self.total > 0 else 0.0


class ModelInfo(BaseModel):
    name: str
    backend: str  # regex, weights, api, llama-cpp
    level: str  # basic, intermediate, expert


class ScoreInfo(BaseModel):
    total: float
    tier: str
    evaluation_level: str
    by_axiom: dict[str, AxiomScore]


class CCReport(BaseModel):
    cc_version: str = "2.0"
    cc_eval_version: str = "1.0.0"
    model: ModelInfo
    score: ScoreInfo
