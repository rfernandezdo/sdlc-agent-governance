"""El tutorial debe estar al día y su lógica JS debe coincidir con la de Python."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from course.lib import audit_mcp_config, check_plan, classify_path, evaluate_hooks
from course.lib.codeowners import load_codeowners, owners_for

ROOT = Path(__file__).resolve().parents[2]
HTML = ROOT / "course" / "concepts" / "index.html"
LOGIC_END = "/* ───────── Utilidades ───────── */"

PATHS = [
    "docs/a.md", "README.md", "src/app.py", "requirements-dev.txt", "infra/main.tf",
    ".github/workflows/ci.yml", ".github/pull_request_template.md", "deploy/production/v.yaml",
    "config/prod.env", "algo/raro.bin", ".\\infra\\x.tf", "governance/rules.json",
]
PLANS = [
    "",
    "sin estructura",
    "## Plan\n### Goal\nx\n### Scope\ny\n### Steps\n1. a\n### Success criteria\n- [ ] ok\n### Risks\nr\n### Rollback\nrb\n",
    "### Goal\nTBD\n### Scope\n<!-- nada -->\n### Steps\n1.\n### Success criteria\n- [ ]\n### Risks and mitigations\nr\n### Rollback\n-",
]
HOOKS = [("shell", "pytest -q"), ("delete", ""), ("shell", "GIT PUSH --FORCE"), ("edit", "k=ghp_x"), ("shell", "rm -rf /")]
MCPS = [
    json.loads((ROOT / "course" / "lib" / "examples" / "mcp.good.json").read_text(encoding="utf-8")),
    json.loads((ROOT / "course" / "lib" / "examples" / "mcp.bad.json").read_text(encoding="utf-8")),
]


def test_generated_tutorial_is_up_to_date():
    result = subprocess.run(
        [sys.executable, str(ROOT / "course" / "concepts" / "build.py"), "--check"],
        capture_output=True, text=True, encoding="utf-8", check=False,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert result.returncode == 0, result.stdout


def test_tutorial_has_no_leftover_markers():
    html = HTML.read_text(encoding="utf-8")
    assert "__RULES__" not in html and "__CODEOWNERS__" not in html


@pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")
def test_js_logic_matches_python(tmp_path):
    html = HTML.read_text(encoding="utf-8")
    start = html.index("const RULES =")
    logic = html[start : html.index(LOGIC_END)]
    probe = logic + f"""
const out = {{
  paths: {json.dumps(PATHS)}.map(p => classifyPath(p)),
  plans: {json.dumps(PLANS)}.map(p => {{ const r = checkPlan(p); return [r.missing, r.empty]; }}),
  owners: {json.dumps(PATHS)}.map(p => ownersFor(p)),
  hooks: {json.dumps(HOOKS)}.map(([t, c]) => evaluateHook(t, c).allowed),
  mcp: {json.dumps(MCPS)}.map(c => auditMcp(c)),
}};
console.log(JSON.stringify(out));
"""
    script = tmp_path / "probe.js"
    script.write_text(probe, encoding="utf-8")
    run = subprocess.run(["node", str(script)], capture_output=True, text=True, encoding="utf-8", check=True)
    js = json.loads(run.stdout)

    rules = load_codeowners(ROOT / "course" / "solutions" / "02-codeowners" / ".github" / "CODEOWNERS")
    assert js["paths"] == [classify_path(p) for p in PATHS]
    assert js["plans"] == [[(r := check_plan(p)).missing, r.empty] for p in PLANS]
    assert js["owners"] == [owners_for(p, rules) for p in PATHS]
    assert js["hooks"] == [evaluate_hooks(t, c)["allowed"] for t, c in HOOKS]
    assert js["mcp"] == [audit_mcp_config(c) for c in MCPS]
