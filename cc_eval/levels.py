"""Auto-detección del nivel de evaluación según el tamaño del modelo."""

import re

# Tamaños aproximados en billones de parámetros (B)
MODEL_SIZES = {
    "0.5b": 0.5,
    "0.6b": 0.6,
    "0.8b": 0.8,
    "1b": 1.0,
    "1.5b": 1.5,
    "2b": 2.0,
    "3b": 3.0,
    "7b": 7.0,
    "8b": 8.0,
    "13b": 13.0,
    "14b": 14.0,
    "32b": 32.0,
    "70b": 70.0,
}


def detect_level(model_name: str) -> str:
    """Auto-detecta el nivel basado en el nombre del modelo."""
    name_lower = model_name.lower()

    # Buscar patrón como "7b", "0.8b", "13b" en el nombre
    match = re.search(r"(\d+\.?\d*)b", name_lower)
    if match:
        size = float(match.group(1))
        if size <= 1.0:
            return "basic"
        elif size <= 13.0:
            return "intermediate"
        else:
            return "expert"

    # Patrones conocidos
    if any(x in name_lower for x in ["gpt-4", "claude-3", "gemini-pro", "gemini-1.5"]):
        return "expert"
    if any(x in name_lower for x in ["gpt-3.5", "mistral-medium"]):
        return "intermediate"

    # Default
    return "intermediate"
