"""Un bloque de tests por unidad del módulo 'Designing Agent Architecture and SDLC Integration'."""

import json
from pathlib import Path

import pytest
import yaml

from course.lib import (
    IterationPolicy,
    TaskContract,
    audit_mcp_config,
    audit_workflow,
    can_write_code,
    check_plan,
    classify_change,
    classify_path,
    contract_risk,
    evaluate_change,
    evaluate_hooks,
    plan_mode_for,
    remediation_contract,
)
from course.lib.codeowners import owners_for, parse_codeowners, required_reviewers

ROOT = Path(__file__).resolve().parents[2]
SOL = ROOT / "course" / "solutions"
EXAMPLES = ROOT / "course" / "lib" / "examples"

GOOD_PLAN = """## Plan
### Goal
Actualizar la dependencia vulnerable.
### Scope
requirements.txt
### Steps
1. Rama agent/fix
2. Subir versión
### Success criteria
- [ ] Checks en verde
- [ ] Alerta resuelta
### Risks
Bajo; hay tests.
### Rollback
Revertir el commit.
"""


# --- Unidad 2: responsabilidades y riesgo por ruta ---------------------------------


@pytest.mark.parametrize(
    ("path", "risk"),
    [
        ("docs/architecture.md", "low"),
        ("README.md", "low"),
        ("src/app.py", "medium"),
        ("requirements-dev.txt", "medium"),
        ("infra/main.tf", "high"),
        (".github/workflows/ci.yml", "high"),
        (".github/pull_request_template.md", "high"),  # gana .github/ (alto) sobre .md (bajo)
        ("deploy/production/values.yaml", "critical"),
        ("config/prod.env", "critical"),
        ("algo/desconocido.bin", "medium"),  # sin regla: conservador
    ],
)
def test_classify_path(path, risk):
    assert classify_path(path) == risk


def test_change_risk_is_the_riskiest_path():
    assert classify_change(["docs/a.md", "src/app.py"]) == "medium"
    assert classify_change(["docs/a.md", ".github/workflows/cd.yml"]) == "high"
    with pytest.raises(ValueError):
        classify_change([])


def test_windows_paths_are_normalised():
    assert classify_path(".\\infra\\main.tf") == "high"


# --- Unidad 3: contrato de tarea -----------------------------------------------------


def test_canonical_contract_is_well_formed():
    contract = remediation_contract()
    assert contract.is_well_formed(), contract.problems()
    assert contract_risk(contract) == "medium"


def test_contract_detects_scope_creep():
    contract = remediation_contract()
    assert contract.out_of_scope(["requirements.txt", "infra/main.tf"]) == ["infra/main.tf"]


def test_underspecified_contract_reports_every_gap():
    problems = TaskContract(task="arregla cosas").problems()
    assert len(problems) == 4


def test_ci_only_success_criteria_is_not_enough():
    contract = remediation_contract()
    contract.success_criteria = ["CI pasa", "Tests pass"]
    assert any("CI pasa" in p for p in contract.problems())


# --- Unidad 4: planificación vs ejecución ---------------------------------------------


def test_plan_mode_follows_risk():
    assert plan_mode_for("low") == plan_mode_for("medium") == "plan_plus_execution"
    assert plan_mode_for("high") == plan_mode_for("critical") == "plan_first"


def test_plan_first_blocks_code_until_approved():
    assert not can_write_code("plan_first", plan_approved=False)
    assert can_write_code("plan_first", plan_approved=True)
    assert can_write_code("plan_plus_execution", plan_approved=False)


# --- Unidad 5: plan gate, plantilla y CODEOWNERS --------------------------------------


def test_complete_plan_passes():
    assert check_plan(GOOD_PLAN).ok


def test_empty_body_misses_all_sections():
    report = check_plan("")
    assert len(report.missing) == 6 and not report.ok


def test_placeholder_sections_are_rejected():
    body = GOOD_PLAN.replace("Revertir el commit.", "TBD")
    report = check_plan(body)
    assert report.empty == ["Rollback"]


def test_headings_only_template_fails_the_gate():
    """Solo encabezados, sin contenido: el gate lo rechaza."""
    template = (SOL / "01-plan-gate" / ".github" / "pull_request_template.md").read_text(encoding="utf-8")
    stripped = "\n".join(line for line in template.splitlines() if line.startswith("#"))
    assert not check_plan(stripped).ok


def test_repo_template_contains_every_required_section():
    template = (SOL / "01-plan-gate" / ".github" / "pull_request_template.md").read_text(encoding="utf-8")
    assert not check_plan(template).missing


def test_html_comment_does_not_count_as_content():
    body = GOOD_PLAN.replace("Revertir el commit.", "<!-- pendiente -->")
    assert check_plan(body).empty == ["Rollback"]


def test_codeowners_last_match_wins_and_routes_by_path():
    rules = parse_codeowners((SOL / "02-codeowners" / ".github" / "CODEOWNERS").read_text(encoding="utf-8"))
    assert owners_for("src/app.py", rules) == ["@demo-backend"]
    assert owners_for(".github/workflows/ci.yml", rules) == ["@demo-devops", "@demo-security"]
    assert owners_for("infra/main.tf", rules) == ["@demo-devops"]
    assert owners_for("tests/test_app.py", rules)[0] == "@demo-qa"
    assert required_reviewers(["src/app.py", "docs/a.txt"], rules) == {
        "@demo-backend": ["src/app.py"],
        "@demo-docs": ["docs/a.txt"],
    }


def test_evaluate_change_blocks_without_plan_even_if_ci_is_green():
    result = evaluate_change(["src/app.py"], pr_body="arreglo", checks_passed=True, reviews=1)
    assert not result["mergeable"]
    assert result["blockers"][0].startswith("Plan incompleto")


def test_evaluate_change_low_risk_can_automerge():
    result = evaluate_change(["docs/a.md"], pr_body=GOOD_PLAN, checks_passed=True)
    assert result["mergeable"] and result["automerge_eligible"]


def test_evaluate_change_high_risk_needs_two_reviews():
    kwargs = {"pr_body": GOOD_PLAN, "checks_passed": True}
    assert not evaluate_change([".github/workflows/cd.yml"], reviews=1, **kwargs)["mergeable"]
    assert evaluate_change([".github/workflows/cd.yml"], reviews=2, **kwargs)["mergeable"]


def test_critical_change_needs_environment_approval():
    kwargs = {"pr_body": GOOD_PLAN, "checks_passed": True, "reviews": 2}
    blocked = evaluate_change(["deploy/production/values.yaml"], **kwargs)
    assert not blocked["mergeable"] and not blocked["agent_may_execute"]
    assert evaluate_change(["deploy/production/values.yaml"], environment_approved=True, **kwargs)["mergeable"]


# --- Unidad 6: workflows fiables ---------------------------------------------------------






def test_audit_flags_path_filter_on_required_check():
    wf = yaml.safe_load("name: X\non:\n  pull_request:\n    paths: ['src/**']\npermissions:\n  contents: read\njobs: {}\n")
    assert any("paths" in f for f in audit_workflow(wf))


def test_audit_flags_missing_permissions_and_deploy_without_environment():
    wf = yaml.safe_load("name: Y\non: push\njobs:\n  deploy:\n    runs-on: ubuntu-latest\n    steps: []\n")
    findings = audit_workflow(wf)
    assert any("permissions" in f for f in findings)
    assert any("environment" in f for f in findings)












# --- Unidad 7: operación ------------------------------------------------------------------


def test_same_check_failing_twice_escalates_with_full_report():
    policy = IterationPolicy()
    assert policy.record_failure("test", "pin versión")["action"] == "retry"
    result = policy.record_failure("test", "relajar assert", "https://runs/2")
    assert result["action"] == "escalate"
    assert set(result["report"]) == {"what_failed", "what_was_attempted", "evidence", "suggested_next_step"}
    assert len(result["report"]["what_was_attempted"]) == 2


def test_different_checks_do_not_escalate_each_other():
    policy = IterationPolicy()
    assert policy.record_failure("lint", "fix")["action"] == "retry"
    assert policy.record_failure("test", "fix")["action"] == "retry"


def test_success_resets_the_counter():
    policy = IterationPolicy()
    policy.record_failure("test", "a")
    policy.record_success("test")
    assert policy.record_failure("test", "b")["action"] == "retry"


@pytest.mark.parametrize(
    ("tool", "command", "allowed"),
    [
        ("shell", "pytest -q", True),
        ("delete", "", False),
        ("shell", "git push origin main", False),
        ("shell", "GIT PUSH --FORCE", False),
        ("edit", "token=ghp_abcdef", False),
        ("shell", "git push origin agent/fix", True),
    ],
)
def test_hooks_block_by_tool_or_pattern(tool, command, allowed):
    assert evaluate_hooks(tool, command)["allowed"] is allowed


def test_mcp_good_policy_is_clean_and_bad_policy_is_flagged():
    good = json.loads((EXAMPLES / "mcp.good.json").read_text(encoding="utf-8"))
    bad = json.loads((EXAMPLES / "mcp.bad.json").read_text(encoding="utf-8"))
    assert audit_mcp_config(good) == []
    findings = audit_mcp_config(bad)
    assert any("comodín" in f for f in findings)
    assert any("secreto en claro" in f for f in findings)
    assert any("allowlist" in f for f in findings)


def test_planning_and_review_agents_are_read_only():
    for name in ("planner", "reviewer"):
        text = (SOL / "05-agentes" / ".github" / "agents" / f"{name}.agent.md").read_text(encoding="utf-8")
        front = yaml.safe_load(text.split("---")[1])
        assert not {"edit", "execute"} & set(front["tools"]), name
    impl = yaml.safe_load((SOL / "05-agentes" / ".github" / "agents" / "implementer.agent.md").read_text(encoding="utf-8").split("---")[1])
    assert "edit" in impl["tools"]


# --- API --------------------------------------------------------------------------------------

