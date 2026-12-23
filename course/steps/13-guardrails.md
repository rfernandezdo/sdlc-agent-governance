# Paso 13 · Aprobación humana y ajustes de GitHub

Unidad de Learn: [Controles de gobernanza](https://learn.microsoft.com/en-us/training/modules/governance-guardrails-operations/3-enforce-governance-github-controls) · [Flujos con humanos](https://learn.microsoft.com/en-us/training/modules/governance-guardrails-operations/4-design-human-workflows)

## Concepto

La gobernanza no vive en la documentación: se **hace cumplir** con la plataforma. Defensa en profundidad: *rulesets* (PR obligatoria, checks requeridos, CODEOWNERS,
sin force-push), *environments* con reviewers y un **guardrail** que exige que una PR abierta por un agente tenga al menos una aprobación de **una persona**.

## Qué hacer

1. Crea `.github/workflows/agent-guardrails.yml` (`pull_request` y `pull_request_review`), job llamado exactamente `Human approval for agent PRs`, con permisos de solo lectura y un `actions/github-script` que:
   si el autor es un bot, liste las reviews (`pulls.listReviews`) y falle salvo que haya una `APPROVED` de un usuario de tipo `User`.
2. En **Settings → Rules → Rulesets** crea uno para `main` con: PR obligatoria, checks requeridos (`Require plan`, `Lint`, `Test`, `Security analysis`, `Human approval for agent PRs`), revisión de Code Owners, y bloqueo de force-push y borrado.
3. Activa *push protection* de secret scanning.
4. Anota lo que has configurado en `docs/governance-settings.md` como lista de tareas marcadas (`- [x]`), al menos 5.

## Cómo se valida

El workflow y su script cumplen lo anterior y el documento registra ≥5 ajustes hechos.
(Los ajustes en sí no pueden leerse con el token del workflow; el registro es tu evidencia de auditoría.)

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
