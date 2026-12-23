# Paso 3 · Outputs, `needs` y puertas por evento

Unidad de Learn: [Workflows fiables](https://learn.microsoft.com/en-us/training/modules/design-agent-architecture-integration/6-reliable-workflows)

## Concepto

Los **outputs** son el contrato entre jobs: un *step* escribe en `$GITHUB_OUTPUT`, el *job* lo expone en `outputs:` y otro job
lo lee con `needs.<job>.outputs.<x>`. Si no lo declaras, el siguiente job recibe vacío.
Además, un workflow pensado para PR puede dispararse con `workflow_dispatch` o `schedule`, donde `github.event.pull_request`
no existe: protege esos jobs con `if: github.event_name == 'pull_request'`.

## Qué hacer

Crea `.github/workflows/handoff.yml` con triggers `pull_request` y `workflow_dispatch`, y:

1. un job `plan` con un step `id: generate_plan` que escriba `plan=...` en `$GITHUB_OUTPUT` y lo exponga en `outputs:`;
2. un job `implement` con `needs: plan` que imprima `${{ needs.plan.outputs.plan }}`;
3. un tercer job, solo para PR, con la puerta `if: github.event_name == 'pull_request'`.

## Cómo se valida

Hay un output de job originado en un step y escrito en `GITHUB_OUTPUT`, un consumidor con `needs` que lo lee y un job protegido por evento.

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
