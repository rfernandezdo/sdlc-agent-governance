# Paso 5 · Perfiles de agente y orquestador

Unidad de Learn: [Operar agentes](https://learn.microsoft.com/en-us/training/modules/design-agent-architecture-integration/7-agent-operations-controls) · [Recuperación y subagentes](https://learn.microsoft.com/en-us/training/modules/multi-agent-systems-orchestration/7-scale-failure-recovery)

## Concepto

Un perfil de agente tiene tres fronteras: **capacidad** (qué herramientas, con *allowlist*), **visibilidad** y **delegación**
(qué subagentes puede invocar). Los agentes de planificación y revisión deben ser de **solo lectura**; solo el de implementación edita.
Instruir «no edites» es una guía; quitar la herramienta `edit` es **cumplimiento**.

Cuidado: un agente con `disable-model-invocation: true` no puede invocarse como subagente y rompe la orquestación.

## Qué hacer

Crea en `.github/agents/` tres ficheros `*.agent.md` con frontmatter YAML:

- `planner.agent.md`: `tools: ["read", "search"]`.
- `implementer.agent.md`: añade `edit` (y `execute` si lo necesitas).
- `orchestrator.agent.md`: `agents: [planner, implementer]` y al menos un `handoffs:` cuyo `agent:` sea uno de ellos.

## Cómo se valida

`planner` sin `edit`/`execute`; `implementer` con `edit`; el orquestador lista ambos subagentes, existen, son invocables y los handoffs apuntan a ellos.

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
