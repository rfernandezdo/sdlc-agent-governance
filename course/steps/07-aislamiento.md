# Paso 7 · Aislamiento, concurrencia y trazabilidad

Unidad de Learn: [Aislar la ejecución](https://learn.microsoft.com/en-us/training/modules/multi-agent-systems-orchestration/4-execution-isolation-permissions-concurrency) · [Observabilidad](https://learn.microsoft.com/en-us/training/modules/multi-agent-systems-orchestration/6-system-observability-evidence-workflows)

## Concepto

Con varios agentes en un repo hay que aislar: una **rama por agente** (`agent/<rol>/<ticket>`), permisos mínimos y **concurrencia**
acotada. El grupo `${{ github.workflow }}-${{ github.ref }}` aísla por workflow *y* rama; usar solo `github.ref` bloquearía
workflows no relacionados. Y cada acción debe ser **atribuible**: título `[agent: dependency] …`, etiquetas y secciones de evidencia en la PR.

## Qué hacer

Crea `.github/workflows/agent-pr-conventions.yml` con trigger `pull_request` que, **si la rama empieza por `agent/`**, valide:

- el nombre de rama `agent/<rol>/<ticket>` (roles: `dependency`, `refactor`, `security`, `docs`);
- el título `[agent: <rol>] <resumen>`.

Con `permissions` de solo lectura y `concurrency` (`group` con `github.workflow` y `github.ref`, `cancel-in-progress: true`).
Pasa rama y título por `env:`. Asegúrate también de que tu plantilla de PR tiene secciones de evidencia, riesgos y rollback.

## Cómo se valida

Trigger, permisos sin escritura, concurrencia por workflow+rama con cancelación, validación de ambas convenciones y plantilla con secciones de observabilidad.

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
