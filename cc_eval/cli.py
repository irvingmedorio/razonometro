"""CLI principal para cc-eval."""

import json
import os
import time
from collections import Counter

import click
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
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
from .report import generate_html, generate_report, save_report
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


def show_banner():
    console.print()
    console.print(
        Panel.fit(
        "[bold cyan]   ~[ Razonometro ]~   [/]\n"
        "[white]Reasoning-Test — Evaluador de Razonamiento para LLMs[/]",
            box=box.ROUNDED,
            border_style="cyan",
        )
    )
    console.print()


def menu_principal():
    show_banner()
    console.print("[bold]Que queres hacer?[/]\n")
    console.print("  [1] [cyan]Evaluar[/] un modelo")
    console.print("  [2] [yellow]Generar badge[/] desde reporte")
    console.print("  [3] [green]Enviar[/] resultado al leaderboard")
    console.print("  [0] [red]Salir[/]")
    console.print()
    return Prompt.ask("[bold]Opción", choices=["0", "1", "2", "3"], default="1")


def menu_evaluar():
    console.print("\n[bold cyan]╼ Evaluar modelo ╾[/]\n")
    modelo = Prompt.ask("[bold]Nombre del modelo")
    origen = Prompt.ask(
        "[bold]Donde esta el modelo",
        choices=["ollama local", "openai", "otro server"],
        default="ollama local",
    )
    if origen == "ollama local":
        os.environ["OPENAI_API_BASE"] = "http://localhost:11434/v1"
        os.environ["OPENAI_API_KEY"] = "not-needed"
    elif origen == "openai":
        key = Prompt.ask("[bold]API key de OpenAI", password=True)
        os.environ["OPENAI_API_KEY"] = key
        os.environ["OPENAI_API_BASE"] = "https://api.openai.com/v1"
    else:
        base = Prompt.ask("[bold]URL base de la API")
        key = Prompt.ask("[bold]API key (si requiere)", default="")
        os.environ["OPENAI_API_BASE"] = base
        if key:
            os.environ["OPENAI_API_KEY"] = key
    modo = Prompt.ask(
        "[bold]Modo de evaluacion",
        choices=["regex", "weights", "api"],
        default="regex",
    )
    nivel = Prompt.ask(
        "[bold]Nivel (vacío = auto-detectado)",
        choices=["", "basic", "intermediate", "expert"],
        default="",
    )
    nivel = nivel or None
    dinamico = Prompt.ask(
        "[bold]Tipo de tests",
        choices=["dinámicos", "estáticos"],
        default="dinámicos",
    )
    es_dinamico = dinamico == "dinámicos"
    count = None
    seed = None

    if es_dinamico:
        count_str = Prompt.ask("[bold]Tests por axioma", default="5")
        count = int(count_str)
        seed_str = Prompt.ask(
            "[bold]Semilla (vacío = aleatorio)",
            default="",
        )
        seed = int(seed_str) if seed_str else None

    return modelo, modo, nivel, es_dinamico, count, seed


@click.group(invoke_without_command=True)
@click.pass_context
def main(ctx):
    """Razonometro / Reasoning-Test — Evaluador de Razonamiento para LLMs."""
    if ctx.invoked_subcommand is None:
        while True:
            opcion = menu_principal()
            if opcion == "0":
                console.print("\n[dim]Nos vemos.[/]\n")
                break
            elif opcion == "1":
                args = menu_evaluar()
                evaluar_flow(*args)
            elif opcion == "2":
                badge_flow()
            elif opcion == "3":
                submit_flow()
            console.print("\n[dim]─────────────────────────────[/]\n")


def evaluar_flow(modelo, modo, nivel, dinamico, count, seed):
    if not nivel:
        nivel = detect_level(modelo)

    if dinamico:
        set_seed(seed)
        tests = generate_dynamic_tests(count_per_axiom=count, level=nivel)
    else:
        tests = LEVELS.get(nivel, TESTS_INTERMEDIATE)

    # Resumen de tests
    console.print("\n[bold cyan]╼ Tests a ejecutar ╾[/]\n")
    console.print(f"  Modelo: [white]{modelo}[/]")
    console.print(f"  Nivel: [cyan]{nivel}[/] | Modo: [cyan]{modo}[/]")

    if dinamico:
        console.print("  Tipo: [yellow]dinámicos[/]")
        if seed is not None:
            console.print(f"  Semilla: [green]{seed}[/] (reproducible)")
        else:
            console.print("  [dim]Sin semilla — anti-memorización[/]")
    else:
        console.print("  Tipo: estáticos")

    # Contar tests por axioma

    ax_counts = Counter(t["axiom"] for t in tests)
    console.print("\n  [bold]Tests por axioma:[/]")
    for ax, cnt in sorted(ax_counts.items()):
        console.print(f"    {ax}: [cyan]{cnt}[/]")
    console.print(f"    [bold]TOTAL: {len(tests)} tests[/]\n")

    # Mostrar 3 ejemplos
    console.print("  [dim]Ejemplos de preguntas:[/]")
    for t in tests[:3]:
        prompt_preview = t["prompt"][:80] + ("..." if len(t["prompt"]) > 80 else "")
        console.print(f"    [dim]•[/] [italic]{prompt_preview}[/]")

    judge = get_judge(modo, modelo)

    results = {}
    total_passed = 0
    total_tests = 0
    fallos = []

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
            else:
                fallos.append(
                    {
                        "axiom": ax,
                        "prompt": test["prompt"],
                        "response": res.get("model_response", "")[:150],
                        "violations": {k: v for k, v in res.get("violations", {}).items() if v > 0},
                    }
                )

    report = generate_report(modelo, modo, nivel, results)
    save_report(report)
    with open("cc-score-report.html", "w", encoding="utf-8") as f:
        f.write(generate_html(report, fallos))
    console.print("[green]Reporte HTML guardado: cc-score-report.html[/]")

    table = Table(title="Resultados CC-Eval", box=box.SIMPLE_HEAVY)
    table.add_column("Axioma", style="cyan")
    table.add_column("Pasaron", justify="right")
    table.add_column("Total", justify="right")
    table.add_column("Rate", justify="right")

    for ax, score in report.score.by_axiom.items():
        color = "green" if score.rate >= 90 else ("yellow" if score.rate >= 75 else "red")
        table.add_row(ax, str(score.passed), str(score.total), f"[{color}]{score.rate}%[/]")

    tier_color = {
        "Tier 3": "green",
        "Tier 2": "yellow",
        "Tier 1": "blue",
    }.get(report.score.tier[:7], "red")

    table.add_row(
        "[bold]TOTAL[/]",
        f"[bold]{total_passed}[/]",
        f"[bold]{total_tests}[/]",
        f"[bold {tier_color}]{report.score.total}%[/]",
    )
    console.print(table)

    if fallos:
        console.print(f"\n[bold red]Fallaron {len(fallos)} tests:[/]")
        for f in fallos[:10]:
            console.print(f"  [red]✗[/] [bold]{f['axiom']}[/]")
            console.print(f"    [dim]Pregunta:[/] {f['prompt'][:100]}")
            console.print(f"    [dim]Respuesta:[/] {f['response'][:100]}")
            viol = ", ".join(f"{k}={v}" for k, v in f["violations"].items())
            if viol:
                console.print(f"    [dim]Violaciones:[/] [red]{viol}[/]")
        if len(fallos) > 10:
            console.print(f"  [dim]... y {len(fallos) - 10} mas[/]")

    console.print(f"\n[bold {tier_color}]Tier: {report.score.tier}[/]")


def badge_flow():
    ruta = Prompt.ask(
        "[bold]Ruta del reporte JSON",
        default="cc-score-report.json",
    )
    try:
        with open(ruta, "r") as f:
            data = json.load(f)
        rep = CCReport(**data)
        generate_badge(rep)
        console.print(f"[green]Badge generado desde {ruta}[/]")
    except FileNotFoundError:
        console.print(f"[red]Archivo no encontrado: {ruta}[/]")
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]Error: {e}[/]")


def submit_flow(ruta="cc-score-report.json"):
    console.print("\n[yellow]Para subir tu resultado al leaderboard:[/]")
    console.print("  1. Hacé fork del repo cc-eval en GitHub")
    console.print(f"  2. Copiá [bold]{ruta}[/] a la carpeta [bold]reports/[/]")
    console.print("  3. Abrí un Pull Request")
    console.print(
        "\n[dim]El bot de GitHub Actions valida y actualiza el leaderboard automáticamente.[/]"
    )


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
    evaluar_flow(model, mode, level, dynamic, dynamic_count, seed)


@main.command()
@click.option("--report", default="cc-score-report.json", help="Ruta al reporte JSON")
def badge(report):
    """Genera un badge SVG a partir de un reporte."""
    try:
        with open(report, "r") as f:
            data = json.load(f)
        rep = CCReport(**data)
        generate_badge(rep)
        console.print(f"[green]Badge generado desde {report}[/]")
    except FileNotFoundError:
        console.print(f"[red]Archivo no encontrado: {report}[/]")
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]Error: {e}[/]")


@main.command()
@click.option("--report", default="cc-score-report.json", help="Ruta al reporte JSON")
def submit(report):
    """Prepara el reporte para envío al leaderboard (vía PR)."""
    submit_flow(report)


@main.command()
@click.option("--model", required=True, help="Nombre del modelo A")
@click.option("--model-b", required=True, help="Nombre del modelo B")
@click.option("--mode", default="regex", type=click.Choice(["regex", "weights", "api"]))
@click.option("--dynamic-count", default=3, type=int)
@click.option("--seed", default=42, type=int)
def compare(model, model_b, mode, dynamic_count, seed):
    """Compara dos modelos lado a lado."""
    from .conformance.dynamic import generate_dynamic_tests, set_seed

    set_seed(seed)
    tests = generate_dynamic_tests(count_per_axiom=dynamic_count, level="basic")
    judge_a = get_judge(mode, model)
    judge_b = get_judge(mode, model_b)

    console.print(f"\n[bold cyan]Comparando:[/] [white]{model}[/] vs [white]{model_b}[/]\n")

    results_a, results_b = {"passed": 0, "total": 0}, {"passed": 0, "total": 0}
    for test in tests:
        for res, results in [
            (judge_a.evaluate(test["prompt"], "", ""), results_a),
            (judge_b.evaluate(test["prompt"], "", ""), results_b),
        ]:
            results["total"] += 1
            if res["passed"]:
                results["passed"] += 1

    table = Table(title="Comparacion", box=box.SIMPLE_HEAVY)
    table.add_column("Modelo", style="cyan")
    table.add_column("Pasaron", justify="right")
    table.add_column("Total", justify="right")
    table.add_column("Rate", justify="right")
    for nom, res in [(model, results_a), (model_b, results_b)]:
        rate = res["passed"] / res["total"] * 100 if res["total"] else 0
        c = "green" if rate >= 90 else ("yellow" if rate >= 75 else "red")
        table.add_row(nom, str(res["passed"]), str(res["total"]), f"[{c}]{rate:.1f}%[/]")
    console.print(table)


@main.command()
def init():
    """Genera archivo de configuracion .cc-eval.toml."""
    if os.path.exists(".cc-eval.toml"):
        confirm = Prompt.ask(
            "[yellow]Ya existe .cc-eval.toml. Sobrescribir?", choices=["si", "no"], default="no"
        )
        if confirm != "si":
            return
    config = """[cc-eval]
mode = "regex"
dynamic = true
dynamic_count = 5
api_base = "http://localhost:11434/v1"
"""
    with open(".cc-eval.toml", "w") as f:
        f.write(config)
    console.print("[green]Configuracion guardada en .cc-eval.toml[/]")
    console.print("Editá el archivo para cambiar defaults.")
    console.print("Despues corre: [bold]cc-eval evaluate --model tu-modelo[/]")


@main.command()
@click.option("--model", required=True, help="Modelo a monitorear")
@click.option("--mode", default="regex", type=click.Choice(["regex", "weights", "api"]))
@click.option("--interval", default=60, type=int, help="Segundos entre evaluaciones")
def watch(model, mode, interval):
    """Evalua un modelo cada N segundos."""
    console.print(f"[bold cyan]Watch mode:[/] {model} cada {interval}s")
    console.print("[dim]Presioná Ctrl+C para detener[/]\n")
    try:
        while True:
            evaluar_flow(model, mode, None, True, 3, None)
            console.print(f"\n[dim]Proxima evaluacion en {interval}s...[/]")
            time.sleep(interval)
    except KeyboardInterrupt:
        console.print("\n[yellow]Watch mode detenido.[/]")


if __name__ == "__main__":
    main()
