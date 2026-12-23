"""Evaluación integral de un cambio propuesto por un agente (unidades 2-6)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .codeowners import load_codeowners, required_reviewers
from .plan import check_plan, plan_mode_for
from .rules import autonomy_for, classify_change, classify_path

DEFAULT_CODEOWNERS = Path(__file__).resolve().parents[1] / "solutions" / "02-codeowners" / ".github" / "CODEOWNERS"


def evaluate_change(
    changed_paths: list[str],
    pr_body: str = "",
    checks_passed: bool = False,
    reviews: int = 0,
    environment_approved: bool = False,
    codeowners_path: str | Path = DEFAULT_CODEOWNERS,
) -> dict[str, Any]:
    """Decide qué controles aplican y si el cambio puede fusionarse.

    El agente propone; la política acepta. `blockers` lista todo lo que falta.
    """
    risk = classify_change(changed_paths)
    autonomy = autonomy_for(risk)
    plan = check_plan(pr_body)
    owners = required_reviewers(changed_paths, load_codeowners(codeowners_path))

    blockers: list[str] = []
    if not plan.ok:
        blockers.append(plan.message())
    if not checks_passed:
        blockers.append("Checks requeridos sin pasar")
    if reviews < autonomy["min_reviews"]:
        blockers.append(f"Reviews insuficientes: {reviews}/{autonomy['min_reviews']}")
    if autonomy["requires_environment_approval"] and not environment_approved:
        blockers.append("Falta la aprobación del environment (el agente prepara, no ejecuta)")

    return {
        "risk": risk,
        "per_path": {p: classify_path(p) for p in changed_paths},
        "autonomy": autonomy["autonomy"],
        "plan_mode": plan_mode_for(risk),
        "agent_may_execute": autonomy["agent_may_execute"],
        "automerge_eligible": autonomy["automerge"] and not blockers,
        "required_owner_reviews": owners,
        "plan_ok": plan.ok,
        "blockers": blockers,
        "mergeable": not blockers,
    }
