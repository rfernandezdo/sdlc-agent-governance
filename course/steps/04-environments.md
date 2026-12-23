# Paso 4 · Environment de producción y mínimo privilegio

Unidad de Learn: [Workflows fiables](https://learn.microsoft.com/en-us/training/modules/design-agent-architecture-integration/6-reliable-workflows) · [Controles de operación](https://learn.microsoft.com/en-us/training/modules/design-agent-architecture-integration/7-agent-operations-controls)

## Concepto

Autonomía por riesgo: lo **crítico** (despliegues a producción, secretos) lo *prepara* el agente pero **no lo ejecuta**.
Un job con `environment: production` se pausa hasta que un *reviewer* requerido lo aprueba. Y el `GITHUB_TOKEN` debe tener
el mínimo: lectura por defecto, escritura solo donde haga falta.

## Qué hacer

1. En **Settings → Environments** crea `production` y añade tu usuario como *Required reviewer* (restringe las ramas a `main`).
2. Crea `.github/workflows/deploy.yml` con:
   - `workflow_dispatch`;
   - `permissions: contents: read` a nivel de workflow;
   - `concurrency` para evitar despliegues solapados (en producción, `cancel-in-progress: false`: se encola, no se cancela);
   - un job con `environment: name: production`.

## Cómo se valida

Permisos declarados (`contents: read`), `concurrency` presente, trigger manual y un job que usa el environment `production`.
(El environment lo configuras tú en Settings; el validador solo puede leer ficheros.)

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
