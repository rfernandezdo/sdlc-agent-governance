# Paso 1 · Plan estructurado y Plan Gate

Unidad de Learn: [Gobernanza de PR](https://learn.microsoft.com/en-us/training/modules/design-agent-architecture-integration/5-pull-request-governance-controls)

## Concepto

Un agente **propone**; las personas y la política **aceptan**. Para poder revisar la *intención* y no solo el diff,
el plan debe vivir en la descripción de la PR. Y para que no se pueda saltar, un workflow lo exige y se marca
como **check requerido**.

> El ejemplo de Learn solo comprueba que *exista* un fichero de plantilla. Aquí vamos un paso más allá:
> el gate lee la descripción real de la PR y falla si falta una sección.

## Qué hacer

1. Crea `.github/pull_request_template.md` con una sección **Plan** que tenga estos encabezados:
   `Goal`, `Scope`, `Steps`, `Success criteria`, `Risks`, `Rollback`. Añade también `Evidencia` y un enlace a issue (`Closes #`).
2. Crea `.github/workflows/plan-gate.yml`:
   - se dispara con `pull_request` (**sin** filtro `paths`: un check requerido debe reportar siempre);
   - pasa la descripción de la PR por `env:` (`github.event.pull_request.body`) y **no** uses `${{ }}` dentro de `run:`;
   - comprueba con `grep` que cada una de las seis secciones existe, y falla si no.

## Cómo se valida

La plantilla contiene las seis secciones; el workflow tiene el trigger correcto, sin `paths`, lee el cuerpo por `env`
y no interpola expresiones en `run`.

<details><summary>Pistas</summary>

- El cuerpo de la PR es texto controlado por quien la abre: pasarlo por `env:` evita la inyección de comandos.
- `grep -Eiq "^#{2,6}[[:space:]]+Goal"` detecta un encabezado `## Goal`, `### Goal`, etc.
</details>

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
