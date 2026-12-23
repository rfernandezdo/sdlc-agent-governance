<header>

# Agentes de IA en el SDLC con GitHub: curso práctico

_Construye, paso a paso y verificado por GitHub Actions, los controles técnicos para operar agentes de forma segura: planes, PR, CODEOWNERS, workflows fiables, orquestación multi-agente, memoria y estado, evaluación, hooks, MCP y gobernanza._

</header>

## Qué vas a aprender

Basado en los módulos de Microsoft Learn del path [Developing in agentic AI systems](https://learn.microsoft.com/en-us/training/paths/github-agentic-systems-part-two/github-agentic-systems-part-two) y [Designing agent architecture and SDLC integration](https://learn.microsoft.com/en-us/training/modules/design-agent-architecture-integration/).

| Módulo | Pasos |
|---|---|
| **A · Arquitectura de agentes y SDLC** | 1 Plan Gate · 2 CODEOWNERS · 3 Outputs y `needs` · 4 Environments y mínimo privilegio |
| **B · Multi-agente y orquestación** | 5 Perfiles y orquestador · 6 Fan-out/fan-in · 7 Aislamiento y trazabilidad · 8 Conflictos y escalado |
| **C · Memoria, estado y evaluación** | 9 Fuentes de verdad y estado · 10 Evaluación y CodeQL |
| **D · Gobernanza y operaciones** | 11 Autonomía por riesgo · 12 Hooks y MCP · 13 Aprobación humana y rulesets · 14 Auditoría continua |

Cada paso se resuelve **editando ficheros reales** del repositorio (workflows, plantillas, perfiles de agente, políticas). No hay simuladores: lo que construyes es lo que usarías en un proyecto.

## Cómo empezar

1. Pulsa **Use this template → Create a new repository** y crea tu copia. Un repositorio **público** no consume minutos de Actions.
2. Espera unos 20 segundos y recarga: aparecerá un issue **Curso** con el paso 1.
3. Sigue las instrucciones del issue. Cada vez que fusiones algo en `main`, el workflow **Curso** comprueba tu repositorio y, si está bien, publica el siguiente paso.

**Requisitos:** cuenta de GitHub, conocimientos básicos de Git y de GitHub Actions. Los pasos 4, 11 y 13 incluyen ajustes en *Settings* que requieren permisos de administración del repositorio. El paso 10 usa CodeQL (gratis en repos públicos).

## Material de apoyo

- `course/concepts/index.html`: repaso interactivo de los conceptos (ábrelo en el navegador).
- `course/solutions/`: solución de referencia de cada paso. **Es un spoiler**: úsala solo para comparar.
- `course/extras/`: ejemplos adicionales (workflows reutilizables, plantillas de issue, guion de demo).

## Para quien mantiene la plantilla

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -q tests course/tests   # cada validador falla antes y pasa tras aplicar su solución
```

Estructura: `course/steps.yml` (orden), `course/steps/*.md` (texto de cada paso), `course/checks.py` (validadores),
`course/solutions/NN-*/` (solución), `course/engine.py` (motor).

### Software factory (mantenimiento automático)

`factory/` detecta novedades que pueden dejar obsoleto el curso y abre issues `course-update`:
changelog de GitHub (por palabras clave → pasos), módulos de Microsoft Learn (`baseline` en
`factory/sources.yml`) y versiones mayores nuevas de las actions de `course/solutions`.

- `factory-watch.yml`: cada lunes (o a mano, con `dry_run`). Máximo 5 issues por ejecución, sin duplicados.
- `factory-assign.yml`: cuando una persona etiqueta un issue como `agent-ready`, lo asigna al Copilot cloud agent.
  Requiere el secreto `COPILOT_ASSIGN_TOKEN` (token fine-grained de usuario) y licencia de Copilot; sin él solo avisa.
- `AGENTS.md` y `copilot-setup-steps.yml`: instrucciones y entorno del agente.

Todo está protegido para ejecutarse solo en este repositorio, no en las copias de los alumnos.
