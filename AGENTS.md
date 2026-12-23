# Instrucciones para agentes (mantenimiento de la plantilla)

> Este fichero es para quien **mantiene la plantilla del curso**. Si estás en una copia de un alumno, ignóralo.

## Qué es este repositorio

Plantilla estilo GitHub Skills con 14 pasos. Un workflow valida el repositorio del alumno y avanza un issue.
Estructura: `course/steps.yml` (orden), `course/steps/NN-*.md` (texto), `course/checks.py` (validador `check_NN`),
`course/solutions/NN-*/` (solución de referencia), `course/engine.py` (motor), `factory/` (detección de novedades).

## Cómo actualizar un paso (cuando un issue `course-update` te lo pide)

Un paso son **tres piezas que deben cambiar juntas**: el texto (`steps/NN-*.md`), el validador (`checks.py`) y la solución (`solutions/NN-*/`).
Añade o ajusta un test en `course/tests/test_course.py` (incluida una mutación que debe seguir fallando).

## Definition of Done (obligatoria)

```
ruff check --isolated .
pytest -q tests course/tests
```

Ambos en verde antes de abrir la PR. La PR debe incluir las secciones Goal, Scope, Steps, Success criteria, Risks y Rollback.

## Límites

- No modifiques `course/engine.py`, `.github/workflows/course.yml` ni los workflows de `factory` salvo que el issue lo pida expresamente.
- No añadas secretos, tokens ni permisos de escritura nuevos a ningún workflow.
- No fijes versiones que no hayas comprobado en la fuente oficial; enlaza la fuente en la PR.
- Cada cambio debe ser pequeño y revisable. Si dudas del alcance, para y pregunta en el issue.
- Si la fuente es un módulo de Learn, sube su `baseline` en `factory/sources.yml` en la misma PR.
