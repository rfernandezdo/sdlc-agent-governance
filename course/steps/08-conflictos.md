# Paso 8 · Conflictos y escalado

Unidad de Learn: [Detectar y resolver conflictos](https://learn.microsoft.com/en-us/training/modules/multi-agent-systems-orchestration/5-conflict-resolution-github-arbitration)

## Concepto

Hay cuatro tipos de conflicto: **textual**, **semántico** (fusiona limpio pero rompe), **de política** y **esfuerzo duplicado**.
Se detectan pronto con una validación de merge como check requerido, y se resuelven con enrutado por CODEOWNERS y **escalado explícito**:
a la segunda vez que falla lo mismo, se para la iteración automática y se informa a una persona.

## Qué hacer

1. Crea `.github/workflows/merge-validation.yml` (`pull_request`): checkout con `fetch-depth: 0` y un step que ejecute
   `git fetch origin main` y `git merge --no-commit origin/main`.
2. Crea `docs/escalation-policy.md` con los umbrales («**dos veces**») y el formato del informe de escalado:
   secciones **Qué entró en conflicto**, **Qué se intentó** y **Opciones**.

## Cómo se valida

El workflow clona historial completo y simula el merge; el documento recoge umbral e informe.

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
