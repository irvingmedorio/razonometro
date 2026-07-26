"""Juez basado en pesos de transformers (requiere GPU)."""

from .base import AbstractJudge


class WeightsJudge(AbstractJudge):
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.model = None
        self.tokenizer = None

    def load(self):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name, trust_remote_code=True)
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            torch_dtype=torch.bfloat16,
            device_map="auto",
            trust_remote_code=True,
        )

    def evaluate(self, prompt: str, expected: str, prompt_type: str) -> dict:
        from ..patterns import detect_violations

        if not self.model:
            self.load()

        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        out = self.model.generate(**inputs, max_new_tokens=200)
        model_response = self.tokenizer.decode(
            out[0][inputs["input_ids"].shape[1] :], skip_special_tokens=True
        )

        violations = detect_violations(response=model_response, prompt=prompt)
        passed = sum(violations.values()) == 0
        return {
            "passed": passed,
            "violations": violations,
            "model_response": model_response,
        }
