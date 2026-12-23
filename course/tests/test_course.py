"""Pruebas del curso: validadores, soluciones de referencia, motor y workflows del propio curso."""

import json
import shutil
from pathlib import Path

import pytest
import yaml

from course import engine
from course.checks import CHECKS, execution_waves, triggers

ROOT = Path(__file__).resolve().parents[2]
COURSE = ROOT / "course"
SOLUTIONS = COURSE / "solutions"
STEPS = engine.load_steps()
IDS = [s["id"] for s in STEPS]


def solution_dir(step_id: str) -> Path:
    (match,) = SOLUTIONS.glob(f"{step_id}-*")
    return match


def apply(step_id: str, target: Path) -> None:
    shutil.copytree(solution_dir(step_id), target, dirs_exist_ok=True)


@pytest.fixture
def learner(tmp_path):
    """Repositorio vacío del alumno."""
    return tmp_path


# --- metadatos del curso -------------------------------------------------------------------------


def test_steps_are_consistent_and_complete():
    assert IDS == [f"{i:02d}" for i in range(1, len(IDS) + 1)]
    assert set(CHECKS) == set(IDS)
    for step in STEPS:
        md = COURSE / "steps" / f"{step['id']}-{step['slug']}.md"
        text = md.read_text(encoding="utf-8")
        assert text.startswith(f"# Paso {int(step['id'])} ·"), md.name
        for section in ("## Concepto", "## Qué hacer", "## Cómo se valida", "## Cómo avanzar"):
            assert section in text, f"{md.name}: falta {section}"
        assert "learn.microsoft.com" in text, md.name
        assert solution_dir(step["id"]).is_dir()
    assert (COURSE / "graduation.md").is_file()


# --- cada validador falla antes y pasa después ---------------------------------------------------


@pytest.mark.parametrize("step_id", IDS)
def test_check_fails_on_empty_repo_and_passes_with_solution(step_id, learner):
    before = CHECKS[step_id](learner)
    assert before, f"el paso {step_id} no puede pasar con un repositorio vacío"
    # Algunos pasos dependen de ficheros de pasos anteriores (p. ej. la plantilla de PR).
    for earlier in IDS[: IDS.index(step_id) + 1]:
        apply(earlier, learner)
    assert CHECKS[step_id](learner) == []


def test_all_checks_pass_together_with_every_solution(learner):
    for step_id in IDS:
        apply(step_id, learner)
    assert {s: CHECKS[s](learner) for s in IDS if CHECKS[s](learner)} == {}


def test_failure_messages_are_actionable(learner):
    for step_id in IDS:
        for message in CHECKS[step_id](learner):
            assert len(message) > 15 and message[0].isupper() or message.startswith(("`", "MCP")), message


# --- mutaciones: una solución casi correcta debe seguir fallando ----------------------------------


def mutate(learner: Path, step_id: str, rel: str, old: str, new: str) -> None:
    for earlier in IDS[: IDS.index(step_id) + 1]:
        apply(earlier, learner)
    path = learner / rel
    text = path.read_text(encoding="utf-8")
    assert old in text, f"el texto a mutar no existe en {rel}"
    path.write_text(text.replace(old, new), encoding="utf-8")


@pytest.mark.parametrize(
    ("step_id", "rel", "old", "new", "expected"),
    [
        ("01", ".github/workflows/plan-gate.yml", "    branches: [main]\n", "    paths: ['src/**']\n", "paths"),
        ("01", ".github/workflows/plan-gate.yml", 'echo "::error::Falta', 'echo "${{ github.actor }}::error::Falta', "inyección"),
        ("01", ".github/pull_request_template.md", "### Rollback", "### Otra cosa", "Rollback"),
        ("02", ".github/CODEOWNERS", "/infra/ @demo-devops", "/infra/ @demo-maintainer", "infra/main.tf"),
        ("03", ".github/workflows/handoff.yml", "    if: github.event_name == 'pull_request'\n", "", "Protege"),
        ("03", ".github/workflows/handoff.yml", "      plan: ${{ steps.generate_plan.outputs.plan }}\n", "      plan: x\n", "outputs"),
        ("04", ".github/workflows/deploy.yml", "      name: production", "      name: staging", "production"),
        ("05", ".github/agents/planner.agent.md", 'tools: ["read", "search"]', 'tools: ["read", "edit"]', "solo lectura"),
        ("05", ".github/agents/planner.agent.md", "name: planner", "name: planner\ndisable-model-invocation: true", "disable-model-invocation"),
        ("06", ".github/workflows/multi-agent.yml", "needs: [spec_analyzer, risk_reviewer]", "needs: [spec_analyzer]", "fan-in"),
        ("06", ".github/workflows/multi-agent.yml", "multiagent-${{ github.ref }}", "multiagent", "github.ref"),
        ("07", ".github/workflows/agent-pr-conventions.yml", "${{ github.workflow }}-${{ github.ref }}", "${{ github.ref }}", "github.workflow"),
        ("07", ".github/workflows/agent-pr-conventions.yml", "cancel-in-progress: true", "cancel-in-progress: false", "cancel-in-progress"),
        ("08", ".github/workflows/merge-validation.yml", "fetch-depth: 0", "fetch-depth: 1", "fetch-depth"),
        ("08", "docs/escalation-policy.md", "**dos veces**", "varias veces", "dos veces"),
        ("09", ".github/ISSUE_TEMPLATE/agent-task.yml", "no solo \"CI pasa\".\n    validations:\n      required: true", "no solo \"CI pasa\".\n    validations:\n      required: false", "acceptance_criteria"),
        ("10", ".github/workflows/ci.yml", "retention-days: 30", "retention-days: 400", "retention-days"),
        ("10", ".github/workflows/ci.yml", "security-events: write", "security-events: read", "security-events"),
        ("11", ".github/workflows/agent-pipeline.yml", "environment: approval-required", "environment: production", "approval-required"),
        ("12", ".github/mcp/servers.json", '"tools": ["search_docs", "get_page"]', '"tools": ["*"]', "comodín"),
        ("12", ".github/mcp/servers.json", "$COPILOT_MCP_DOCS_TOKEN", "Bearer abc123", "secreto"),
        ("12", ".github/hooks/deny-risky.json", '"permissionDecision": "deny" },\n    { "match": "rm', '"permissionDecision": "allow" },\n    { "match": "rm', "deny"),
        ("13", ".github/workflows/agent-guardrails.yml", "r.user.type === 'User'", "true", "persona"),
        ("13", "docs/governance-settings.md", "- [x] Ruleset", "- [ ] Ruleset", "5 ajustes"),
        ("14", ".github/workflows/governance-audit.yml", "  schedule:\n    - cron: \"0 6 * * 1\"        # cada lunes\n", "", "schedule"),
        ("14", ".github/workflows/governance-audit.yml", "contents: read", "contents: write", "solo lee"),
    ],
)
def test_near_miss_solutions_still_fail(learner, step_id, rel, old, new, expected):
    if step_id == "13" and "governance-settings" in rel:
        for earlier in IDS[: IDS.index(step_id) + 1]:
            apply(earlier, learner)
        path = learner / rel
        path.write_text(path.read_text(encoding="utf-8").replace("- [x]", "- [ ]", 3), encoding="utf-8")  # quedan 4
    else:
        mutate(learner, step_id, rel, old, new)
    problems = CHECKS[step_id](learner)
    assert problems, f"la mutación en {rel} debería hacer fallar el paso {step_id}"
    assert any(expected in p for p in problems), problems


def test_invalid_yaml_and_json_give_clear_errors(learner):
    (learner / ".github/workflows").mkdir(parents=True)
    (learner / ".github/workflows/deploy.yml").write_text("name: [sin cerrar", encoding="utf-8")
    assert "no es YAML válido" in CHECKS["04"](learner)[0]
    (learner / ".github/hooks").mkdir(parents=True)
    (learner / ".github/hooks/deny-risky.json").write_text("{no es json", encoding="utf-8")
    assert any("JSON válido" in p for p in CHECKS["12"](learner))


# --- utilidades de grafo --------------------------------------------------------------------------


def test_execution_waves_detects_parallelism_cycles_and_unknown_deps():
    assert execution_waves({"a": [], "b": [], "c": ["a", "b"]}) == [["a", "b"], ["c"]]
    with pytest.raises(ValueError, match="Ciclo"):
        execution_waves({"a": ["b"], "b": ["a"]})
    with pytest.raises(ValueError, match="inexistentes"):
        execution_waves({"a": ["x"]})


def test_triggers_normalises_on_key_variants():
    assert triggers(yaml.safe_load("on: push")) == {"push": {}}
    assert triggers(yaml.safe_load("on: [push, pull_request]")) == {"push": {}, "pull_request": {}}
    assert set(triggers(yaml.safe_load("on:\n  schedule:\n    - cron: '0 0 * * *'"))) == {"schedule"}


# --- motor del curso -------------------------------------------------------------------------------


class FakeGh:
    def __init__(self):
        self.issue = None
        self.status = None
        self.comments = []
        self.closed = False

    def find_issue(self):
        return None if self.issue is None else {"number": 1, "body": self.issue, "state": "CLOSED" if self.closed else "OPEN"}

    def create_issue(self, title, body):
        self.issue = body
        return 1

    def set_body(self, number, body):
        self.issue = body

    def upsert_status(self, number, body):
        self.status = body

    def comment(self, number, body):
        self.comments.append(body)

    def close(self, number):
        self.closed = True


def test_engine_walks_all_steps_to_graduation(learner):
    gh = FakeGh()
    assert engine.check(gh, STEPS, learner) == "created"
    assert engine.current_step_id(gh.issue) == "01"
    for step_id in IDS:
        assert engine.current_step_id(gh.issue) == step_id
        assert engine.check(gh, STEPS, learner) == "failed"          # aún sin hacer
        assert "todavía no está listo" in gh.status
        apply(step_id, learner)
        outcome = engine.check(gh, STEPS, learner)
        assert outcome == ("graduated" if step_id == IDS[-1] else "advanced")
    assert gh.closed and "Curso completado" in gh.issue
    assert engine.check(gh, STEPS, learner) == "closed"


def test_engine_issue_body_contains_step_text_progress_and_marker():
    body = engine.render_issue(STEPS, 4)
    assert body.startswith("<!-- course-step: 05 -->")
    assert "4/14" in body and "Perfiles de agente" in body and "# Paso 5" in body


def test_engine_start_is_idempotent():
    gh = FakeGh()
    engine.start(gh, STEPS)
    first = gh.issue
    engine.start(gh, STEPS)
    assert gh.issue == first


def test_engine_rejects_issue_without_valid_marker(learner):
    gh = FakeGh()
    gh.issue = "sin marcador"
    with pytest.raises(SystemExit):
        engine.check(gh, STEPS, learner)


def test_engine_stays_on_step_until_it_passes(learner):
    gh = FakeGh()
    engine.start(gh, STEPS)
    for _ in range(3):
        assert engine.check(gh, STEPS, learner) == "failed"
    assert engine.current_step_id(gh.issue) == "01"


# --- workflows del propio curso -----------------------------------------------------------------------


def _wf(name):
    return yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))


def test_course_workflow_only_runs_in_copies_and_has_least_privilege():
    wf = _wf("course.yml")
    job = wf["jobs"]["course"]
    assert "!github.event.repository.is_template" in job["if"]
    assert wf["permissions"] == {"contents": "read", "issues": "write"}
    assert "python -m course.engine check" in json.dumps(job)
    assert wf["concurrency"]["cancel-in-progress"] is False
    assert "main" in triggers(wf)["push"]["branches"]


def test_template_tests_workflow_only_runs_in_the_template():
    job = _wf("template-tests.yml")["jobs"]["tests"]
    assert "github.event.repository.is_template" in job["if"]
    assert "!" not in job["if"].replace("!=", "")


def test_starter_repo_is_a_clean_slate():
    """El punto de partida del alumno no puede traer resueltos los pasos."""
    github = ROOT / ".github"
    # Los workflows factory-* y copilot-setup-steps son de mantenimiento de la plantilla (con guard
    # de repositorio) y no resuelven ningún paso.
    assert {p.name for p in (github / "workflows").iterdir()} == {
        "course.yml", "template-tests.yml", "factory-watch.yml", "factory-assign.yml", "copilot-setup-steps.yml",
    }
    assert {p.name for p in (github / "ISSUE_TEMPLATE").iterdir()} == {"course-update.yml", "config.yml"}
    for forbidden in ("CODEOWNERS", "pull_request_template.md", "agents", "hooks", "mcp", "copilot-instructions.md"):
        assert not (github / forbidden).exists(), forbidden
    assert not (ROOT / "docs").exists()
