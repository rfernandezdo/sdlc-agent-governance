# Paso 9 · Memoria, fuentes de verdad y estado

Unidad de Learn: [Estrategias de memoria](https://learn.microsoft.com/en-us/training/modules/memory-state-evaluation/2-agent-memory-strategies) · [Estado y deriva de contexto](https://learn.microsoft.com/en-us/training/modules/memory-state-evaluation/3-agent-state-context-drift)

## Concepto

Memoria **corta** (el contexto de la tarea), **larga** (conocimiento estable: instrucciones del repo) y **externa** (issues, PR, artefactos:
la fuente de verdad). Regla: una fuente de verdad por tipo de información — requisitos en el *issue*, decisiones en la *PR*, reglas de validación en las
*instrucciones del repositorio*, resultados en *logs y artefactos*. La **PR es el ancla de estado**: permite retomar el trabajo desde cualquier herramienta
y detectar *deriva de contexto* (cuando lo que hace el agente ya no coincide con el objetivo).

## Qué hacer

1. Crea `.github/copilot-instructions.md` con una sección de **fuentes de verdad** que diga dónde vive cada cosa (Issue, PR, instrucciones, artefactos).
2. Crea el formulario `.github/ISSUE_TEMPLATE/agent-task.yml` con un campo `id: acceptance_criteria` **obligatorio** (`validations.required: true`).
3. Comprueba que tu plantilla de PR enlaza el issue (`Closes #`).

## Cómo se valida

Instrucciones con las fuentes de verdad, formulario con criterios de aceptación obligatorios y plantilla de PR con enlace a issue.

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
