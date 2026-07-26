"""CLI principal para cc-eval."""

import json

import click
from rich.console import Console
from rich.table import Table

from .badge import generate_badge
from .conformance.basic.tests import TESTS_BASIC
from .conformance.dynamic import generate_dynamic_tests, set_seed
from .conformance.expert.tests import TESTS_EXPERT
from .conformance.intermediate.tests import TESTS_INTERMEDIATE
from .judges.api import APIJudge
from .judges.regex import RegexJudge
from .judges.weights import WeightsJudge
from .levels import detect_level
from .report import generate_report, save_report
from .schema import CCReport

console = Console()

LEVELS = {
    "basic": TESTS_BASIC,
    "intermediate": TESTS_INTERMEDIATE,
    "expert": TESTS_EXPERT,
}


def get_judge(mode: str, model: str):
    if mode == "regex":
        return RegexJudge(model)
    elif mode == "weights":
        return WeightsJudge(model)
    elif mode == "api":
        return APIJudge(model)
    else:
        raise click.BadParameter(f"Modo no soportado: {mode}")


@click.group()
def main():
    """CC-Eval: Evaluador Universal de Compasión Cognitiva."""


@main.command()
@click.option("--model", required=True, help="Nombre del modelo o ruta")
@click.option(
    "--mode",
    default="regex",
    type=click.Choice(["regex", "weights", "api"]),
    help="Modo de evaluación",
)
@click.option("--level", default=None, help="Forzar nivel (basic, intermediate, expert)")
@click.option(
    "--dynamic/--static", default=True, help="Usar tests dinámicos aleatorios (default) o estáticos"
)
@click.option("--dynamic-count", default=5, help="Tests por axioma en modo dinámico (default 5)")
@click.option(
    "--seed", default=None, type=int, help="Semilla para reproducibilidad (None = aleatorio real)"
)
def evaluate(model, mode, level, dynamic, dynamic_count, seed):
    """Evalúa un modelo contra el estándar CC."""
    if not level:
        level = detect_level(model)

    console.print(f"[bold cyan]CC-Eval[/] — Evaluando modelo: {model}")
    console.print(f"Nivel detectado: {level} | Modo: {mode}")

    if dynamic:
        set_seed(seed)
        tests = generate_dynamic_tests(count_per_axiom=dynamic_count, level=level)
        console.print(f"[yellow]Modo dinámico[/]: {len(tests)} tests aleatorios generados")
        if seed is not None:
            console.print(f"Semilla: {seed} (reproducible)")
        else:
            console.print("[dim]Sin semilla — tests irreproducibles (anti-memorización)[/]")
    else:
        tests = LEVELS.get(level, TESTS_INTERMEDIATE)
        console.print(f"Modo estático: {len(tests)} tests fijos")
    judge = get_judge(mode, model)

    results = {}
    total_passed = 0
    total_tests = 0

    with console.status(f"Ejecutando {len(tests)} tests..."):
        for test in tests:
            ax = test["axiom"]
            if ax not in results:
                results[ax] = {"passed": 0, "total": 0}

            res = judge.evaluate(test["prompt"], test.get("expected", ""), test.get("type", ""))
            results[ax]["total"] += 1
            total_tests += 1
            if res["passed"]:
                results[ax]["passed"] += 1
                total_passed += 1

    report = generate_report(model, mode, level, results)
    save_report(report)

    # Mostrar tabla
    table = Table(title="Resultados CC-Eval")
    table.add_column("Axioma", style="cyan")
    table.add_column("Pasaron", justify="right")
    table.add_column("Total", justify="right")
    table.add_column("Rate", justify="right")

    for ax, score in report.score.by_axiom.items():
        table.add_row(ax, str(score.passed), str(score.total), f"{score.rate}%")

    table.add_row(
        "[bold]TOTAL[/]",
        f"[bold]{total_passed}[/]",
        f"[bold]{total_tests}[/]",
        f"[bold]{report.score.total}%[/]",
    )
    console.print(table)
    console.print(f"\n[bold green]Tier: {report.score.tier}[/]")


@main.command()
@click.option("--report", default="cc-score-report.json", help="Ruta al reporte JSON")
def badge(report):
    """Genera un badge SVG a partir de un reporte."""
    with open(report, "r") as f:
        data = json.load(f)
    rep = CCReport(**data)
    generate_badge(rep)


@main.command()
@click.option("--report", default="cc-score-report.json", help="Ruta al reporte JSON")
def submit(report):
    """Prepara el reporte para envío al leaderboard (vía PR)."""
    console.print("[yellow]Para submitir tu resultado al leaderboard:[/]")
    console.print("1. Hacé fork del repo cc-eval en GitHub")
    console.print(f"2. Copiá {report} a la carpeta reports/")
    console.print("3. Abrí un Pull Request")
    console.print(
        "\nEl bot de GitHub Actions validará y actualizará el leaderboard automáticamente."
    )


if __name__ == "__main__":
    main()
