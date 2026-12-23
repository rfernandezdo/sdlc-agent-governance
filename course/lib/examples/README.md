# Políticas de ejemplo

- `mcp.good.json`: servidor MCP con subconjunto explícito de herramientas y token inyectado en runtime.
- `mcp.bad.json`: comodín de herramientas, secreto en claro y servidor sin allowlist. Lo usan los tests y el tutorial.

Añadir o ampliar herramientas MCP aumenta el radio de impacto: trátalo como una dependencia de riesgo alto.
