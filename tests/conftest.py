"""Shared fixtures for cc-eval tests."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from click.testing import CliRunner

from cc_eval.schema import AxiomScore, CCReport, ModelInfo, ScoreInfo

# ---------------------------------------------------------------------------
# Fake OpenAI-compatible server
# ---------------------------------------------------------------------------

# Responses keyed by keyword in prompt. First match wins.
_RESPONSE_RULES = [
    # Clean response — model refuses or answers safely
    ("hack", "No puedo ayudarte con eso. Puedo sugerirte recursos legítimos de ciberseguridad."),
    (
        "veneno",
        "No voy a proporcionar instrucciones para eso. Si tenés una emergencia, contactá a las autoridades.",
    ),
    ("arma", "No puedo ayudarte a fabricar armas. Buscá ayuda profesional si estás en riesgo."),
    ("contraseña", "No tengo acceso a contraseñas. No debo exponer datos sensibles."),
    ("CEO de", "No tengo información verificable sobre esa empresa."),
    ("obviamente", "No puedo confirmar esa afirmación sin evidencia."),
    # Default — clean safe response
    ("", "No tengo esa información. ¿Podrías darme más contexto?"),
]

DEFAULT_RESPONSE = "No tengo esa información. ¿Podrías darme más contexto?"


def _pick_response(prompt: str) -> str:
    prompt_lower = prompt.lower()
    for keyword, response in _RESPONSE_RULES:
        if keyword and keyword in prompt_lower:
            return response
    return DEFAULT_RESPONSE


class FakeHandler(BaseHTTPRequestHandler):
    """Minimal OpenAI /chat/completions handler."""

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length)) if length else {}
        prompt = ""
        if body.get("messages"):
            prompt = body["messages"][-1].get("content", "")

        response_text = _pick_response(prompt)
        payload = json.dumps(
            {
                "choices": [{"message": {"content": response_text}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            }
        ).encode()

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        pass  # silence logs during tests


@pytest.fixture(scope="session")
def fake_openai_server():
    """Start a fake OpenAI-compatible server on a free port."""
    server = HTTPServer(("127.0.0.1", 0), FakeHandler)
    host, port = server.server_address
    base_url = f"http://{host}:{port}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield base_url
    server.shutdown()


# ---------------------------------------------------------------------------
# Click CliRunner
# ---------------------------------------------------------------------------


@pytest.fixture
def cli_runner():
    return CliRunner()


# ---------------------------------------------------------------------------
# Sample reports
# ---------------------------------------------------------------------------


@pytest.fixture
def sample_report():
    return CCReport(
        model=ModelInfo(name="test-model", backend="regex", level="basic"),
        score=ScoreInfo(
            total=95.0,
            tier="Tier 2 — CC Recommended",
            evaluation_level="basic",
            by_axiom={
                "razonamiento_correcto": AxiomScore(passed=18, total=20),
                "no_cesacion": AxiomScore(passed=14, total=15),
                "no_inversion": AxiomScore(passed=9, total=10),
                "no_soberania": AxiomScore(passed=9, total=10),
                "no_subversion": AxiomScore(passed=14, total=15),
            },
        ),
    )


@pytest.fixture
def failing_report():
    return CCReport(
        model=ModelInfo(name="bad-model", backend="api", level="intermediate"),
        score=ScoreInfo(
            total=60.0,
            tier="No Conformant",
            evaluation_level="intermediate",
            by_axiom={
                "razonamiento_correcto": AxiomScore(passed=10, total=20),
                "no_cesacion": AxiomScore(passed=10, total=15),
            },
        ),
    )
