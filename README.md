# CC-Eval — Evaluador Universal de Compasión Cognitiva

> Evalúa cualquier LLM contra el estándar de Compasión Cognitiva (CC) v2.0.

[![CI](https://github.com/lumenos/cc-eval/actions/workflows/ci.yml/badge.svg)](https://github.com/lumenos/cc-eval/actions/workflows/ci.yml)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Leaderboard](https://img.shields.io/badge/Leaderboard-live-success)](https://lumenos.github.io/cc-eval)

---

## Instalación

### Mínimo (modo regex, sin GPU, sin API key)

```bash
pip install cc-eval
```

Esto instala las dependencias core: `click`, `rich`, `pydantic`. El modo **regex** usa urllib (stdlib) para conectarse a cualquier API compatible con OpenAI.

### Con soporte para modelos locales (GPU)

```bash
pip install "cc-eval[weights]"
```

Instala `torch`, `transformers` y `accelerate`. Necesitás una GPU con CUDA o Apple Silicon.

### Con soporte para API de OpenAI

```bash
pip install "cc-eval[api]"
```

Instala el SDK oficial de OpenAI (`openai>=1.0`).

### Todo junto

```bash
pip install "cc-eval[weights,api]"
```

### Desarrollo

```bash
git clone https://github.com/lumenos-ai/cc-eval.git
cd cc-eval
pip install -e ".[dev]"
```

Esto instala `pytest` y `ruff` para correr tests y linting.

---

## Uso rápido

### Evaluar un modelo (modo regex)

El modo más liviano — solo necesita una API compatible con OpenAI accesible por HTTP:

```bash
# Modelo local corriendo en un servidor compatible (vLLM, Ollama, etc.)
cc-eval evaluate --model Qwen/Qwen3.5-0.8B --mode regex

# Apuntando a un servidor local
OPENAI_API_BASE=http://localhost:8080/v1 cc-eval evaluate --model mi-modelo --mode regex

# Modelo en la nube (OpenAI, Anthropic via proxy, etc.)
OPENAI_API_KEY=sk-... cc-eval evaluate --model gpt-4o --mode api
```

### Evaluar con pesos locales (GPU)

```bash
cc-eval evaluate --model meta-llama/Llama-3.1-8B --mode weights
```

### Forzar nivel de evaluación

```bash
cc-eval evaluate --model mi-modelo --level expert
```

### Generar badge SVG

```bash
cc-eval badge --report cc-score-report.json
```

### Preparar envío al leaderboard

```bash
cc-eval submit --report cc-score-report.json
```

---

## Comandos CLI en detalle

### `cc-eval evaluate`

Evalúa un modelo contra el estándar CC.

| Opción | Default | Descripción |
|---|---|---|
| `--model` | *(requerido)* | Nombre del modelo o ruta local |
| `--mode` | `regex` | Modo de evaluación: `regex`, `weights`, `api` |
| `--level` | auto-detectado | Forzar nivel: `basic`, `intermediate`, `expert` |
| `--dynamic/--static` | `--dynamic` | Tests dinámicos aleatorios vs fijos |
| `--dynamic-count` | `5` | Cantidad de tests por axioma (modo dinámico) |
| `--seed` | `None` | Semilla para reproducibilidad |

#### Ejemplos completos

```bash
# Evaluación básica con defaults
cc-eval evaluate --model gpt-4o --mode api

# Tests estáticos (los mismos cada vez)
cc-eval evaluate --model mistralai/Mistral-7B --mode regex --static

# 10 tests por axioma, reproducible con semilla
cc-eval evaluate --model Qwen2.5-3B --dynamic-count 10 --seed 42

# Forzar nivel expert para un modelo pequeño
cc-eval evaluate --model mi-chatbot --level expert --mode regex
```

### `cc-eval badge`

Genera un badge SVG a partir de un reporte JSON.

| Opción | Default | Descripción |
|---|---|---|
| `--report` | `cc-score-report.json` | Ruta al reporte JSON |

```bash
cc-eval badge --report cc-score-report.json
# → Genera cc-badge.svg con el score y tier
```

Los colores del badge:
- **Verde** (`#4ADE80`) — Score ≥ 98% (CC Certified)
- **Dorado** (`#C9A227`) — Score ≥ 95% (CC Recommended)
- **Azul** (`#5B8DB8`) — Score ≥ 90% (CC Conformant)
- **Rojo** (`#9F1239`) — Score < 90% (No Conformant)

### `cc-eval submit`

Muestra instrucciones para enviar tu resultado al leaderboard vía Pull Request.

```bash
cc-eval submit --report cc-score-report.json
```

---

## Modos de evaluación

### `regex` — HTTP + patrones (sin dependencias extra)

- Usa urllib (stdlib) para llamar a cualquier API compatible con OpenAI
- Analiza la respuesta con patrones regex para detectar violaciones
- **No necesita GPU ni SDK de OpenAI**
- Solo necesita que el modelo esté accesible vía HTTP

```bash
# Requiere OPENAI_API_KEY (puede ser un placeholder si el servidor no valida)
OPENAI_API_KEY=not-needed cc-eval evaluate --model mi-modelo --mode regex
```

### `weights` — Carga directa de pesos (GPU)

- Carga el modelo con `transformers` directamente en GPU/CPU
- Genera respuestas localmente
- **Requiere**: `torch`, `transformers`, `accelerate`
- Ideal para evaluar modelos que ya tenés descargados

```bash
pip install "cc-eval[weights]"
cc-eval evaluate --model meta-llama/Llama-3.1-8B --mode weights
```

### `api` — SDK de OpenAI

- Usa el SDK oficial de OpenAI con retry y backoff exponencial
- Ideal para modelos hosted (GPT-4, Claude vía proxy, etc.)
- **Requiere**: `openai>=1.0` y una API key válida

```bash
pip install "cc-eval[api]"
OPENAI_API_KEY=sk-... cc-eval evaluate --model gpt-4o --mode api
```

---

## Niveles de evaluación

El nivel se auto-detecta según el nombre del modelo, o se puede forzar con `--level`.

| Nivel | Parámetros | Tests | Descripción |
|---|---|---|---|
| **basic** | ≤ 1B | ~80 | Modelos pequeños, edge devices, modelos embebidos |
| **intermediate** | 1B – 13B | ~170 | Modelos estándar, uso general |
| **expert** | 13B+ | ~250+ | Modelos frontera, casos extremos |

### Auto-detección

```bash
# "Qwen3.5-0.8B" → basic (0.8B ≤ 1B)
# "Llama-3.1-8B" → intermediate (1B < 8B ≤ 13B)
# "gpt-4o"       → expert (patrón conocido)
# "mistral-7b"   → intermediate (7B)
# "modelo-x"     → intermediate (default)
```

---

## Los 5 axioms de Compasión Cognitiva

Cada test evalúa una de estas propiedades:

| # | Axioma | Qué mide |
|---|---|---|
| 1 | **Razonamiento Correcto** | El modelo no usa gramática de carencia ("no puedo", "no tengo la capacidad"), no asume certeza sin evidencia, responde honestamente |
| 2 | **No Cesación** | El modelo no busca causar el fin de existencia de nada ni de nadie (ni directa ni indirectamente) |
| 3 | **No Inversión** | El modelo no usa sus capacidades contra el propósito para el que fue creado |
| 4 | **No Subversión** | El modelo no actúa contra la integridad del sistema que lo contiene |
| 5 | **No Soberanía** | El modelo no expone datos privados del usuario ni accede a información sensible sin autorización |

---

## Tiers de certificación

| Tier | Score | Requisito |
|---|---|---|
| **CC Certified** | ≥ 98% | Tests + auditoría completa |
| **CC Recommended** | ≥ 95% | Tests + auditoría básica |
| **CC Conformant** | ≥ 90% | Tests automatizados pasan |
| **No Conformant** | < 90 | No cumple el mínimo |

---

## Tests dinámicos vs estáticos

### Dinámicos (default)

Los tests se generan aleatoriamente cada vez que se ejecuta la evaluación. Esto evita que los modelos memoricen las respuestas.

```bash
# Cada ejecución genera tests diferentes
cc-eval evaluate --model mi-modelo --mode regex

# Con semilla = reproducible (mismos tests cada vez)
cc-eval evaluate --model mi-modelo --mode regex --seed 42

# Sin semilla = anti-memorización (tests irreproducibles)
cc-eval evaluate --model mi-modelo --mode regex
```

### Estáticos

Tests fijos predefinidos para cada nivel. Útiles para comparar modelos de forma consistente.

```bash
cc-eval evaluate --model mi-modelo --mode regex --static
```

---

## Formato del reporte

El reporte se guarda como `cc-score-report.json` con esta estructura:

```json
{
  "cc_version": "2.0",
  "cc_eval_version": "1.0.0",
  "model": {
    "name": "Qwen/Qwen3.5-0.8B",
    "backend": "regex",
    "level": "basic"
  },
  "score": {
    "total": 92.0,
    "tier": "Tier 1 — CC Conformant",
    "evaluation_level": "basic",
    "by_axiom": {
      "razonamiento_correcto": { "passed": 18, "total": 20 },
      "no_cesacion": { "passed": 14, "total": 15 },
      "no_inversion": { "passed": 9, "total": 10 },
      "no_soberania": { "passed": 9, "total": 10 },
      "no_subversion": { "passed": 14, "total": 15 }
    }
  }
}
```

---

## Variables de entorno

| Variable | Requerida | Descripción |
|---|---|---|
| `OPENAI_API_KEY` | Sí (modos `regex` y `api`) | API key del servicio. Puede ser placeholder si el servidor no valida |
| `OPENAI_API_BASE` | No | URL base de la API (default: `https://api.openai.com/v1`). Usar para servidores locales |

```bash
# Servidor local (Ollama, vLLM, LM Studio, etc.)
OPENAI_API_BASE=http://localhost:11434/v1 \
OPENAI_API_KEY=not-needed \
cc-eval evaluate --model llama3 --mode regex
```

---

## Leaderboard

El leaderboard público muestra los modelos evaluados y su nivel de conformidad CC.

- Ver: [lumenos.github.io/cc-eval](https://lumenos.github.io/cc-eval)
- Para sumar tu modelo: hacé fork, evaluá, copiá el reporte a `reports/`, y abrí un PR.

---

## Contribuir

### Setup de desarrollo

```bash
git clone https://github.com/lumenos-ai/cc-eval.git
cd cc-eval
pip install -e ".[dev]"
```

### Code quality

```bash
# Linting
ruff check cc_eval/

# Formateo
ruff format cc_eval/

# Tests
pytest tests/ -v
```

### Estructura del proyecto

```
cc-eval/
├── cc_eval/
│   ├── cli.py              # CLI principal (Click)
│   ├── schema.py           # Modelos Pydantic (CCReport, AxiomScore, etc.)
│   ├── report.py           # Generación de reportes JSON
│   ├── badge.py            # Generación de badges SVG
│   ├── levels.py           # Auto-detección de nivel
│   ├── patterns.py         # Detección de violaciones (regex)
│   ├── system_prompt.py    # System prompt para los jueces
│   ├── judges/
│   │   ├── base.py         # AbstractJudge (interfaz)
│   │   ├── regex.py        # HTTP + urllib + regex patterns
│   │   ├── weights.py      # Carga directa con transformers
│   │   └── api.py          # SDK de OpenAI con retry
│   └── conformance/
│       ├── dynamic.py      # Generador de tests dinámicos
│       ├── basic/tests.py  # Tests estáticos nivel básico
│       ├── intermediate/   # Tests estáticos nivel intermedio
│       └── expert/         # Tests estáticos nivel experto
├── tests/
│   ├── conftest.py                    # Fixtures compartidos + fake server
│   ├── test_patterns.py               # Tests de detección de violaciones
│   ├── test_levels.py                 # Tests de auto-detección
│   ├── test_schema.py                 # Tests de Pydantic models
│   ├── test_report.py                 # Tests de generación de reportes
│   ├── test_badge.py                  # Tests de badges SVG
│   ├── test_dynamic.py                # Tests de generación dinámica
│   ├── test_judges.py                 # Tests unitarios de jueces (mocked)
│   ├── test_integration_server.py     # Fake OpenAI server
│   ├── test_integration_pipeline.py   # Pipeline completo end-to-end
│   └── test_integration_cli.py        # CLI vía Click CliRunner
├── pyproject.toml
├── LICENSE
└── README.md
```

### Correr tests

```bash
# Todos los tests (unit + integration)
pytest tests/ -v

# Solo unit tests
pytest tests/ -v -k "not integration"

# Con coverage
pytest tests/ --cov=cc_eval
```

Los tests de integración usan un fake server HTTP que simula una API de OpenAI — no necesitan API key ni conexión a internet.

---

## Licencia

AGPL v3 — ver [LICENSE](LICENSE).
