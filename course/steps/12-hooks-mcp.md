# Paso 12 · Hooks y servidores MCP acotados

Unidad de Learn: [Controles de operación](https://learn.microsoft.com/en-us/training/modules/design-agent-architecture-integration/7-agent-operations-controls) · [Hooks y controles de GitHub](https://learn.microsoft.com/en-us/training/modules/governance-guardrails-operations/3-enforce-governance-github-controls)

## Concepto

Un **hook `preToolUse`** inspecciona la acción *antes* de ejecutarla y la deniega si coincide con un patrón: es un punto de control **independiente del razonamiento
del modelo**. Un **servidor MCP** amplía lo que el agente puede hacer, así que se trata como una dependencia de riesgo alto: lista explícita de herramientas
(nada de `*`), y tokens **inyectados en runtime**, nunca en claro en el repositorio.

## Qué hacer

1. Crea `.github/hooks/deny-risky.json` con `"hook": "preToolUse"` y reglas con `"permissionDecision": "deny"` para `sudo`, `rm -rf /` y `curl … | bash`.
2. Crea `.github/mcp/servers.json` con al menos un servidor bajo `mcpServers`, con `tools` explícito y las credenciales como **referencia** (`$MI_TOKEN`), no como valor.

El formato del hook sigue el ejemplo de Learn; compruébalo con la documentación vigente de hooks de Copilot antes de usarlo en producción.

## Cómo se valida

Hook con las tres denegaciones; MCP sin comodines, con allowlist y sin secretos en claro.

## Cómo avanzar

1. Crea una rama, haz el cambio y abre una *pull request*.
2. Fusiónala en `main`. Al hacerlo se ejecuta el workflow **Curso** y comprueba tu repositorio.
3. Si todo está bien, este issue se actualiza con el siguiente paso. Si no, verás debajo un comentario con lo que falta.
