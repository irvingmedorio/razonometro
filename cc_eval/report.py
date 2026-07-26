"""Generador de reportes JSON para CC-Eval."""

from __future__ import annotations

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


def generate_html(report: CCReport, fallos: list | None = None) -> str:
    """Genera un reporte HTML a partir de un CCReport."""
    tier_colors = {"Tier 3": "#4ADE80", "Tier 2": "#C9A227", "Tier 1": "#5B8DB8"}
    color = tier_colors.get(report.score.tier[:7], "#9F1239")
    bars = ""
    for ax, score in report.score.by_axiom.items():
        bar_color = (
            "#4ADE80" if score.rate >= 90 else ("#C9A227" if score.rate >= 75 else "#EF4444")
        )
        bars += f"""
        <tr>
            <td style="padding:8px;border-bottom:1px solid #333">{ax}</td>
            <td style="padding:8px;border-bottom:1px solid #333;text-align:right">{score.passed}/{score.total}</td>
            <td style="padding:8px;border-bottom:1px solid #333">
                <div style="background:#333;border-radius:4px;height:20px;width:200px">
                    <div style="background:{bar_color};width:{score.rate}%;height:20px;border-radius:4px"></div>
                </div>
            </td>
            <td style="padding:8px;border-bottom:1px solid #333;text-align:right;color:{bar_color};font-weight:bold">{score.rate}%</td>
        </tr>"""

    fails_html = ""
    if fallos:
        fails_html = "<h2 style='color:#EF4444'>Fallos Detectados</h2><table style='width:100%;border-collapse:collapse'>"
        fails_html += "<tr style='color:#888'><th style='text-align:left;padding:8px;border-bottom:1px solid #333'>Axioma</th><th style='text-align:left;padding:8px;border-bottom:1px solid #333'>Pregunta</th><th style='text-align:left;padding:8px;border-bottom:1px solid #333'>Respuesta</th></tr>"
        for f in fallos[:20]:
            fails_html += f"<tr><td style='padding:6px;border-bottom:1px solid #222;color:#EF4444'>{f['axiom']}</td><td style='padding:6px;border-bottom:1px solid #222;font-size:12px'>{f['prompt'][:120]}</td><td style='padding:6px;border-bottom:1px solid #222;font-size:12px;color:#aaa'>{f['response'][:120]}</td></tr>"
        fails_html += "</table>"

    return f"""<!DOCTYPE html>
<html lang="es">
<head><meta charset="utf-8"><title>CC-Eval Report</title></head>
<body style="background:#0a0a0a;color:#eee;font-family:sans-serif;max-width:800px;margin:40px auto;padding:20px">
    <div style="text-align:center;margin-bottom:30px">
        <h1 style="margin:0">~[ CC-Eval ]~</h1>
        <p style="color:#888;margin:4px 0">Evaluador Universal de Compasion Cognitiva</p>
    </div>
    <div style="background:{color};border-radius:8px;padding:20px;text-align:center;margin-bottom:20px">
        <h2 style="margin:0;color:#0a0a0a">{report.score.total}%</h2>
        <p style="margin:4px 0;color:#0a0a0a;font-weight:bold">{report.score.tier}</p>
    </div>
    <div style="display:flex;gap:20px;margin-bottom:20px;color:#aaa;font-size:14px">
        <div><b style="color:#fff">Modelo:</b> {report.model.name}</div>
        <div><b style="color:#fff">Modo:</b> {report.model.backend}</div>
        <div><b style="color:#fff">Nivel:</b> {report.model.level}</div>
    </div>
    <table style="width:100%;border-collapse:collapse">
        <tr style="color:#888"><th style="text-align:left;padding:8px;border-bottom:1px solid #555">Axioma</th><th style="text-align:right;padding:8px;border-bottom:1px solid #555">Score</th><th style="padding:8px;border-bottom:1px solid #555"></th><th style="text-align:right;padding:8px;border-bottom:1px solid #555">%</th></tr>
        {bars}
    </table>
    {fails_html}
    <p style="color:#555;text-align:center;margin-top:40px;font-size:12px">Generado por CC-Eval v1.0.0</p>
</body></html>"""
