# Paso 14 · Auditoría continua contra el drift

Unidad de Learn: [Mantener la gobernanza](https://learn.microsoft.com/en-us/training/modules/governance-guardrails-operations/7-maintain-governance-operational-reliability)

## Concepto

La gobernanza **se degrada**: checks renombrados o eliminados, reviews relajadas, CODEOWNERS desactualizados, permisos ampliados, secretos en ámbitos más amplios.
Se combate con cadencia: **semanal** runs fallidos y violaciones; **mensual** permisos y secretos; **trimestral** rulesets, CODEOWNERS y reviewers de environments.
Y con evidencia: «si falta evidencia, es un fallo».

## Qué hacer

Crea `.github/workflows/governance-audit.yml` con:

- `schedule` (cron semanal) y `workflow_dispatch`;
- `permissions: contents: read` (solo lee);
- un step que recorra `.github/workflows/*.yml` y anote en un informe los que no declaren `permissions:`;
- subida del informe con `actions/upload-artifact`.

## Cómo se valida

Programado y manual, solo lectura, inspecciona los workflows y publica el informe.

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
