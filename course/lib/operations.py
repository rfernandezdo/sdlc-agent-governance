"""Operación del agente: iteración segura, hooks, MCP y auditoría (unidad 7)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .rules import load_rules

# --- Política de iteración segura -------------------------------------------------


@dataclass
class IterationPolicy:
    """Si un mismo check requerido falla dos veces, se escala a una persona."""

    max_same_check_failures: int = field(
        default_factory=lambda: load_rules()["iteration"]["max_same_check_failures"]
    )
    failures: dict[str, int] = field(default_factory=dict)
    attempts: list[str] = field(default_factory=list)

    def record_failure(self, check: str, attempted_fix: str, evidence_url: str = "") -> dict[str, Any]:
        self.failures[check] = self.failures.get(check, 0) + 1
        self.attempts.append(f"{check}: {attempted_fix}")
        if self.failures[check] < self.max_same_check_failures:
            return {"action": "retry", "check": check, "failures": self.failures[check]}
        return {
            "action": "escalate",
            "check": check,
            "failures": self.failures[check],
            # Contenido mínimo del informe de escalado que exige el módulo.
            "report": {
                "what_failed": check,
                "what_was_attempted": list(self.attempts),
                "evidence": evidence_url or "(sin enlace de ejecución)",
                "suggested_next_step": f"Revisión humana de '{check}' antes de otro intento",
            },
        }

    def record_success(self, check: str) -> None:
        self.failures.pop(check, None)


# --- Hooks pre-tool-use -----------------------------------------------------------


def evaluate_hooks(tool: str, command: str = "", hooks: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Evalúa los hooks `pre-tool-use`. Es declarativo y no depende del razonamiento del modelo."""
    hooks = hooks if hooks is not None else load_rules()["hooks"]
    for hook in hooks:
        if hook["trigger"] != "pre-tool-use":
            continue
        if tool in hook.get("blocked_tools", []):
            return {"allowed": False, "hook": hook["name"], "reason": hook["message"]}
        lowered = command.lower()
        for pattern in hook.get("blocked_patterns", []):
            if pattern.lower() in lowered:
                return {"allowed": False, "hook": hook["name"], "reason": hook["message"], "matched": pattern}
    return {"allowed": True}


# --- Auditoría de configuración MCP -----------------------------------------------


def audit_mcp_config(config: dict[str, Any]) -> list[str]:
    """Hallazgos sobre una configuración MCP: comodines de herramientas y secretos en claro."""
    rules = load_rules()["mcp"]
    servers = config.get("mcpServers") or config.get("servers") or {}
    findings: list[str] = []
    for name, server in servers.items():
        tools = server.get("tools", [])
        if any(str(t).strip().lower() in rules["wildcard_tokens"] for t in tools):
            findings.append(f"{name}: usa comodín en 'tools'; prefiere un subconjunto explícito")
        if not tools:
            findings.append(f"{name}: sin lista 'tools'; define un allowlist mínimo")
        for section in ("env", "headers"):
            for key, value in (server.get(section) or {}).items():
                looks_secret = any(h in key.lower() for h in rules["secret_key_hints"])
                is_reference = str(value).startswith(tuple(rules["allowed_secret_reference_prefixes"]))
                if looks_secret and not is_reference:
                    findings.append(f"{name}: '{key}' parece un secreto en claro; inyéctalo en runtime")
    return findings


# --- Auditoría de workflows -------------------------------------------------------


def audit_workflow(workflow: dict[str, Any]) -> list[str]:
    """Principios del módulo aplicados a un workflow ya parseado (YAML → dict)."""
    findings: list[str] = []
    name = workflow.get("name", "?")
    # PyYAML interpreta la clave `on` como booleano True (YAML 1.1).
    triggers = workflow.get("on", workflow.get(True, {}))
    if "permissions" not in workflow and not all("permissions" in j for j in workflow.get("jobs", {}).values()):
        findings.append(f"{name}: sin 'permissions' explícitos (mínimo privilegio)")
    perms = workflow.get("permissions")
    if perms == "write-all":
        findings.append(f"{name}: permissions 'write-all'")
    for job_id, job in workflow.get("jobs", {}).items():
        if "deploy" in job_id and "environment" not in job and "uses" not in job:
            findings.append(f"{name}/{job_id}: despliegue sin 'environment' (sin aprobación posible)")
    if isinstance(triggers, dict) and "pull_request" in triggers and "paths" in (triggers["pull_request"] or {}):
        findings.append(
            f"{name}: 'pull_request' con filtro 'paths'; si es un check requerido, "
            "los PR que no toquen esas rutas quedarán esperando el check"
        )
    return findings
