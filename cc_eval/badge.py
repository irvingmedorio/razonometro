"""Generador de badges SVG para reportes CC."""

from .schema import CCReport


def get_color(score: float) -> str:
    if score >= 98:
        return "#4ADE80"  # verde
    if score >= 95:
        return "#C9A227"  # oro
    if score >= 90:
        return "#5B8DB8"  # azul
    return "#9F1239"  # rojo


def generate_badge(report: CCReport, output_path: str = "cc-badge.svg") -> None:
    """Genera un badge SVG con el CC Score."""
    score = report.score.total
    tier = report.score.tier.split(" — ")[-1] if " — " in report.score.tier else report.score.tier
    color = get_color(score)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="180" height="28" viewBox="0 0 180 28">
  <clipPath id="round-corners">
    <rect width="180" height="28" rx="4" ry="4"/>
  </clipPath>
  <g clip-path="url(#round-corners)">
    <rect width="90" height="28" fill="#0a0a0a"/>
    <rect x="90" width="90" height="28" fill="{color}"/>
  </g>
  <text x="45" y="18" fill="#fff" font-family="Verdana,sans-serif" font-size="10" text-anchor="middle">CC {tier}</text>
  <text x="135" y="18" fill="#0a0a0a" font-family="Verdana,sans-serif" font-size="11" font-weight="bold" text-anchor="middle">{score}/100</text>
</svg>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"[OK] Badge guardado: {output_path}")
