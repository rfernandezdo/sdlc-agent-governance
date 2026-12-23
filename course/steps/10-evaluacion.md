# Paso 10 · Señales de evaluación y quality gates

Unidad de Learn: [Señales de evaluación](https://learn.microsoft.com/en-us/training/modules/memory-state-evaluation/5-evaluation-signals-quality-gates) · [Analizar fallos](https://learn.microsoft.com/en-us/training/modules/memory-state-evaluation/6-agent-failures-behavior-improvement)

## Concepto

Que el trabajo de un agente esté «terminado» lo decide la **evidencia**: checks de estado, ejecuciones y artefactos en la PR. Los *required checks* impiden
fusionar sin pasar; los artefactos guardan los resultados (retención 90 días por defecto; ajústala). La seguridad es una señal más: *code scanning*,
*dependency review* y *secret scanning* con *push protection*.

## Qué hacer

Crea `.github/workflows/ci.yml` con:

- `pull_request` **sin** filtro `paths` (y `push` a `main`);
- un job que ejecute `ruff check .` y otro `pytest` (publica `results/junit.xml` con `actions/upload-artifact` y `retention-days` entre 1 y 90);
- un job de CodeQL (`github/codeql-action/init` y `analyze`) con `permissions: security-events: write`.

## Cómo se valida

Trigger sin `paths`, ruff y pytest ejecutados, artefacto con retención acotada y CodeQL con el permiso mínimo necesario.
(CodeQL en repos privados requiere GitHub Code Security.)

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
