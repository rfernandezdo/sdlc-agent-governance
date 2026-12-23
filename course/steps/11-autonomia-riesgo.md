# Paso 11 · Autonomía basada en riesgo

Unidad de Learn: [Autonomía y límites de acción](https://learn.microsoft.com/en-us/training/modules/governance-guardrails-operations/2-define-risk-based-autonomy)

## Concepto

Niveles de autonomía: **solo lectura**, **solo proponer**, **ejecutar con guardrails** y **ejecución con autorización humana**.
La clasificación sigue el impacto y la reversibilidad: *bajo* (docs) se automatiza; *medio* PR + checks; *alto* (workflows, infra) CODEOWNERS y más aprobaciones;
*crítico* (producción, secretos) environment con reviewers. Se avanza de forma **progresiva**: primero solo abre PR; después merge de bajo riesgo; después staging; producción solo con aprobación.

## Qué hacer

1. Crea el environment `approval-required` (con tu usuario como reviewer).
2. Crea `.github/workflows/agent-pipeline.yml` (`workflow_dispatch` con un input `risk`):
   - job `plan`: genera `plan.json`, lo lee con `jq -r .risk plan.json` y expone `risk` como output;
   - job `apply` con `needs: plan`, `if: needs.plan.outputs.risk != 'low'` y `environment: approval-required`;
   - job `apply_auto` con `needs: plan` y `if: needs.plan.outputs.risk == 'low'`, sin aprobación.

## Cómo se valida

Output `risk` leído de `plan.json` con `jq`; un job con environment solo para riesgo no bajo; otro automático solo para bajo; ambos dependen del job que lee el riesgo.

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
