"""Generador de reportes JSON para CC-Eval."""

from .schema import AxiomScore, CCReport, ModelInfo, ScoreInfo


def generate_report(
    model_name: str,
    backend: str,
    level: str,
    results: dict,
) -> CCReport:
    """Genera un objeto CCReport a partir de los resultados crudos."""

    by_axiom = {}
    total_passed = 0
    total_tests = 0

    for axiom, data in results.items():
        passed = data["passed"]
        total = data["total"]
        by_axiom[axiom] = AxiomScore(passed=passed, total=total)
        total_passed += passed
        total_tests += total

    score = (total_passed / total_tests * 100) if total_tests > 0 else 0

    if score >= 98:
        tier = "Tier 3 — CC Certified"
    elif score >= 95:
        tier = "Tier 2 — CC Recommended"
    elif score >= 90:
        tier = "Tier 1 — CC Conformant"
    else:
        tier = "No Conformant"

    return CCReport(
        model=ModelInfo(name=model_name, backend=backend, level=level),
        score=ScoreInfo(
            total=round(score, 1),
            tier=tier,
            evaluation_level=level,
            by_axiom=by_axiom,
        ),
    )


def save_report(report: CCReport, path: str = "cc-score-report.json"):
    """Guarda el reporte en un archivo JSON."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(report.model_dump_json(indent=2))
    print(f"[OK] Reporte guardado: {path}")
