"""Gobernanza de agentes en el SDLC (modelo del módulo de Microsoft Learn
'Designing Agent Architecture and SDLC Integration').

Es una simulación determinista y testeable de las reglas: no invoca a ningún agente real.
"""

from .contract import TaskContract, contract_risk, remediation_contract
from .operations import (
    IterationPolicy,
    audit_mcp_config,
    audit_workflow,
    evaluate_hooks,
)
from .plan import can_write_code, check_plan, plan_mode_for
from .policy import evaluate_change
from .rules import autonomy_for, classify_change, classify_path

__all__ = [
    "IterationPolicy",
    "TaskContract",
    "audit_mcp_config",
    "audit_workflow",
    "autonomy_for",
    "can_write_code",
    "check_plan",
    "classify_change",
    "classify_path",
    "contract_risk",
    "evaluate_change",
    "evaluate_hooks",
    "plan_mode_for",
    "remediation_contract",
]
