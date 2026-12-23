"""Validadores de los pasos del curso.

Cada `check_NN(root)` recibe la raíz del repositorio del alumno y devuelve la lista
de problemas encontrados. Lista vacía = paso superado. Son comprobaciones semánticas
(estructura YAML/JSON, campos, propiedades), no comparaciones de texto exacto, para que
cada persona pueda resolver el paso a su manera.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import yaml

from .lib.codeowners import owners_for, parse_codeowners
from .lib.operations import audit_mcp_config
from .lib.plan import check_plan
from .lib.rules import load_rules

WF = ".github/workflows"
RETENTION_MAX_DAYS = 90  # máximo en repos públicos; el valor por defecto de GitHub


# --------------------------------------------------------------------------- utilidades


def _text(root: Path, rel: str) -> str | None:
    path = root / rel
    return path.read_text(encoding="utf-8") if path.is_file() else None


def _yaml(root: Path, rel: str) -> tuple[dict[str, Any] | None, list[str]]:
    """(contenido, problemas). Un YAML ausente o inválido produce un problema claro."""
    text = _text(root, rel)
    if text is None:
        return None, [f"Falta el fichero `{rel}`"]
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        return None, [f"`{rel}` no es YAML válido: {str(exc).splitlines()[0]}"]
    if not isinstance(data, dict):
        return None, [f"`{rel}` debe ser un mapa YAML"]
    return data, []


def triggers(wf: dict[str, Any]) -> dict[str, Any]:
    """Triggers normalizados a dict. PyYAML parsea la clave `on` como True."""
    raw = wf.get("on", wf.get(True))
    if isinstance(raw, str):
        return {raw: {}}
    if isinstance(raw, list):
        return {item: {} for item in raw}
    return {k: (v or {}) for k, v in (raw or {}).items()}


def jobs(wf: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return wf.get("jobs") or {}


def steps(job: dict[str, Any]) -> list[dict[str, Any]]:
    return job.get("steps") or []


def _needs(job: dict[str, Any]) -> list[str]:
    needs = job.get("needs") or []
    return [needs] if isinstance(needs, str) else list(needs)


def _uses(job: dict[str, Any], prefix: str) -> list[dict[str, Any]]:
    return [s for s in steps(job) if str(s.get("uses", "")).startswith(prefix)]


def _runs(job: dict[str, Any]) -> str:
    return "\n".join(str(s.get("run", "")) for s in steps(job))


def _env_name(job: dict[str, Any]) -> str | None:
    env = job.get("environment")
    return env.get("name") if isinstance(env, dict) else env


def execution_waves(graph: dict[str, list[str]]) -> list[list[str]]:
    """Agrupa jobs en oleadas: los de una misma oleada pueden correr en paralelo."""
    remaining = {k: set(v) for k, v in graph.items()}
    for name, deps in remaining.items():
        unknown = deps - graph.keys()
        if unknown:
            raise ValueError(f"`{name}` depende de jobs inexistentes: {sorted(unknown)}")
    waves: list[list[str]] = []
    done: set[str] = set()
    while remaining:
        ready = sorted(n for n, deps in remaining.items() if deps <= done)
        if not ready:
            raise ValueError("Ciclo de dependencias entre jobs")
        waves.append(ready)
        done.update(ready)
        for n in ready:
            del remaining[n]
    return waves


def _frontmatter(root: Path, rel: str) -> tuple[dict[str, Any] | None, list[str]]:
    text = _text(root, rel)
    if text is None:
        return None, [f"Falta el fichero `{rel}`"]
    parts = text.split("---")
    if not text.lstrip().startswith("---") or len(parts) < 3:
        return None, [f"`{rel}` necesita un frontmatter YAML entre líneas `---`"]
    try:
        data = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return None, [f"El frontmatter de `{rel}` no es YAML válido"]
    return data, []


# ------------------------------------------------------------------------- módulo A


def check_01(root: Path) -> list[str]:
    problems: list[str] = []
    template = _text(root, ".github/pull_request_template.md")
    if template is None:
        problems.append("Falta `.github/pull_request_template.md`")
    else:
        report = check_plan(template)
        if report.missing:
            problems.append("La plantilla no tiene las secciones de plan: " + ", ".join(report.missing))
    wf, errs = _yaml(root, f"{WF}/plan-gate.yml")
    if wf is None:
        return problems + errs
    pr = triggers(wf).get("pull_request")
    if pr is None:
        problems.append("`plan-gate.yml` debe dispararse con `pull_request`")
    elif "paths" in pr:
        problems.append("Sin filtro `paths`: un check requerido debe reportar en todas las PR")
    all_steps = [s for j in jobs(wf).values() for s in steps(j)]
    if not any("github.event.pull_request.body" in str(s.get("env", {})) for s in all_steps):
        problems.append("Pasa la descripción de la PR por una variable de `env:` (`github.event.pull_request.body`)")
    runs = "\n".join(str(s.get("run", "")) for s in all_steps)
    if "${{" in runs:
        problems.append("No interpoles `${{ }}` dentro de `run:`: es una vía de inyección. Usa variables de entorno")
    missing = [n for n in load_rules()["plan_required_sections"] if n.lower() not in runs.lower()]
    if missing:
        problems.append("El gate debe comprobar estas secciones: " + ", ".join(missing))
    return problems


def check_02(root: Path) -> list[str]:
    text = _text(root, ".github/CODEOWNERS")
    if text is None:
        return ["Falta `.github/CODEOWNERS`"]
    rules = parse_codeowners(text)
    default = owners_for("zz-sin-regla/fichero.desconocido", rules)
    if not default:
        return ["Añade una regla por defecto `* @equipo` para que todo tenga propietario"]
    problems = []
    for path in (".github/workflows/ci.yml", "infra/main.tf", "security/policy.md"):
        owners = owners_for(path, rules)
        if not owners:
            problems.append(f"`{path}` no tiene propietario")
        elif owners == default:
            problems.append(f"`{path}` es una ruta sensible: necesita propietarios distintos del equipo por defecto")
    return problems


def check_03(root: Path) -> list[str]:
    wf, errs = _yaml(root, f"{WF}/handoff.yml")
    if wf is None:
        return errs
    problems = []
    trig = triggers(wf)
    for event in ("pull_request", "workflow_dispatch"):
        if event not in trig:
            problems.append(f"`handoff.yml` debe poder dispararse con `{event}`")
    js = jobs(wf)
    producers = [n for n, j in js.items() if any("steps." in str(v) for v in (j.get("outputs") or {}).values())]
    if not producers:
        problems.append("Un job debe exponer `outputs:` con un valor de un step (`steps.<id>.outputs.<x>`)")
    elif not any("GITHUB_OUTPUT" in _runs(js[n]) for n in producers):
        problems.append("El step productor debe escribir en `$GITHUB_OUTPUT`")
    consumers = [n for n, j in js.items() if set(_needs(j)) & set(producers)]
    if producers and not any(f"needs.{p}.outputs" in json.dumps(js[c]) for c in consumers for p in producers):
        problems.append("Otro job debe usar `needs:` y leer `needs.<job>.outputs.<x>`")
    if not any("github.event_name" in str(j.get("if", "")) and "pull_request" in str(j.get("if", "")) for j in js.values()):
        problems.append("Protege los pasos específicos de PR con `if: github.event_name == 'pull_request'`")
    return problems


def check_04(root: Path) -> list[str]:
    wf, errs = _yaml(root, f"{WF}/deploy.yml")
    if wf is None:
        return errs
    problems = []
    perms = wf.get("permissions")
    if not isinstance(perms, dict) or perms == "write-all":
        problems.append("Declara `permissions:` explícitos a nivel de workflow (mínimo privilegio)")
    elif perms.get("contents") != "read":
        problems.append("El permiso por defecto debe ser `contents: read`")
    if not any(_env_name(j) == "production" for j in jobs(wf).values()):
        problems.append("El job de despliegue debe usar `environment: production`")
    if "concurrency" not in wf and not any("concurrency" in j for j in jobs(wf).values()):
        problems.append("Añade `concurrency:` para evitar despliegues solapados")
    if not ({"workflow_dispatch", "push"} & set(triggers(wf))):
        problems.append("Dispáralo con `workflow_dispatch` o `push`")
    return problems


# ------------------------------------------------------------------------- módulo B


def check_05(root: Path) -> list[str]:
    problems: list[str] = []
    profiles: dict[str, dict[str, Any]] = {}
    for name in ("planner", "implementer", "orchestrator"):
        data, errs = _frontmatter(root, f".github/agents/{name}.agent.md")
        problems += errs
        if data is not None:
            profiles[name] = data
    if "planner" in profiles:
        tools = set(profiles["planner"].get("tools") or [])
        if not tools:
            problems.append("`planner` debe declarar `tools:` (allowlist)")
        elif tools & {"edit", "execute"}:
            problems.append("`planner` debe ser de solo lectura: quita `edit` y `execute`")
    if "implementer" in profiles and "edit" not in set(profiles["implementer"].get("tools") or []):
        problems.append("`implementer` necesita la herramienta `edit`")
    if "orchestrator" in profiles:
        orch = profiles["orchestrator"]
        allowed = list(orch.get("agents") or [])
        if not {"planner", "implementer"} <= set(allowed):
            problems.append("`orchestrator` debe listar `planner` e `implementer` en `agents:`")
        for sub in allowed:
            data, _ = _frontmatter(root, f".github/agents/{sub}.agent.md")
            if data is None:
                problems.append(f"El subagente `{sub}` no existe en `.github/agents/`")
            elif data.get("disable-model-invocation") is True:
                problems.append(f"`{sub}` tiene `disable-model-invocation: true`: no se puede invocar como subagente")
        handoffs = orch.get("handoffs") or []
        if not handoffs:
            problems.append("Define al menos un `handoffs:` en el orquestador")
        for h in handoffs:
            if not isinstance(h, dict) or h.get("agent") not in allowed:
                problems.append("Cada handoff debe apuntar (`agent:`) a un subagente de `agents:`")
                break
    return problems


def check_06(root: Path) -> list[str]:
    wf, errs = _yaml(root, f"{WF}/multi-agent.yml")
    if wf is None:
        return errs
    problems = []
    js = jobs(wf)
    try:
        waves = execution_waves({n: _needs(j) for n, j in js.items()})
    except ValueError as exc:
        return [str(exc)]
    fan_out = next((w for w in waves if len(w) >= 2), None)
    if fan_out is None:
        problems.append("Necesitas al menos dos jobs que puedan correr en paralelo (fan-out)")
    else:
        merger = [n for n, j in js.items() if set(fan_out) <= set(_needs(j))]
        if not merger:
            problems.append(f"Falta un job que dependa (`needs:`) de todos: {', '.join(fan_out)} (fan-in)")
        elif not _uses(js[merger[0]], "actions/download-artifact"):
            problems.append("El job de fan-in debe recoger los resultados con `actions/download-artifact`")
        producers = [n for n in fan_out if _uses(js[n], "actions/upload-artifact")]
        if len(producers) < len(fan_out):
            problems.append("Cada job del fan-out debe publicar su resultado con `actions/upload-artifact`")
    conc = wf.get("concurrency") or next((j["concurrency"] for j in js.values() if "concurrency" in j), None)
    group = conc.get("group") if isinstance(conc, dict) else conc
    if not group or "github.ref" not in str(group):
        problems.append("Añade `concurrency.group` con `github.ref` para que no solapen ejecuciones en la misma rama")
    if not isinstance(wf.get("permissions"), dict):
        problems.append("Declara `permissions:` mínimos a nivel de workflow")
    return problems


def check_07(root: Path) -> list[str]:
    wf, errs = _yaml(root, f"{WF}/agent-pr-conventions.yml")
    if wf is None:
        return errs
    problems = []
    if "pull_request" not in triggers(wf):
        problems.append("Debe dispararse con `pull_request`")
    conc = wf.get("concurrency")
    if not isinstance(conc, dict):
        problems.append("Añade `concurrency:` con `group` y `cancel-in-progress`")
    else:
        group = str(conc.get("group", ""))
        if "github.workflow" not in group or "github.ref" not in group:
            problems.append("El grupo debe combinar `github.workflow` y `github.ref`; solo `github.ref` bloquearía otros workflows")
        if conc.get("cancel-in-progress") is not True:
            problems.append("Usa `cancel-in-progress: true` para cancelar ejecuciones obsoletas")
    perms = wf.get("permissions")
    if not isinstance(perms, dict) or any(v == "write" for v in perms.values()):
        problems.append("Permisos de solo lectura (`contents: read`, `pull-requests: read`)")
    raw = json.dumps(wf)
    if "agent/" not in raw:
        problems.append("Valida el nombre de rama `agent/<rol>/<ticket>`")
    if "[agent:" not in raw and "\\\\[agent" not in raw:
        problems.append("Valida el título de PR `[agent: <rol>] <resumen>`")
    template = (_text(root, ".github/pull_request_template.md") or "").lower()
    for word in ("evidencia", "riesgos", "rollback"):
        if word not in template and not (word == "evidencia" and "evidence" in template):
            problems.append(f"La plantilla de PR debe tener una sección de `{word}` (observabilidad)")
    return problems


def check_08(root: Path) -> list[str]:
    wf, errs = _yaml(root, f"{WF}/merge-validation.yml")
    problems = list(errs)
    if wf is not None:
        if "pull_request" not in triggers(wf):
            problems.append("Debe dispararse con `pull_request`")
        all_steps = [s for j in jobs(wf).values() for s in steps(j)]
        if not any(str(s.get("with", {}).get("fetch-depth")) == "0" for s in all_steps):
            problems.append("El checkout necesita `fetch-depth: 0` para poder fusionar con `main`")
        runs = "\n".join(str(s.get("run", "")) for s in all_steps)
        if "git merge --no-commit" not in runs or "origin/main" not in runs:
            problems.append("Un step debe ejecutar `git merge --no-commit origin/main` para detectar conflictos pronto")
    doc = (_text(root, "docs/escalation-policy.md") or "").lower()
    if not doc:
        problems.append("Falta `docs/escalation-policy.md`")
    else:
        for needle, label in (("qué entró en conflicto", "Qué entró en conflicto"), ("qué se intentó", "Qué se intentó"), ("opciones", "Opciones")):
            if needle not in doc:
                problems.append(f"`escalation-policy.md` debe incluir la sección «{label}»")
        if "dos veces" not in doc:
            problems.append("Documenta el umbral de escalado («dos veces»: mismo check o mismo conflicto tras rebase)")
    return problems


# ------------------------------------------------------------------------- módulo C


def check_09(root: Path) -> list[str]:
    problems = []
    instr = (_text(root, ".github/copilot-instructions.md") or "").lower()
    if not instr:
        problems.append("Falta `.github/copilot-instructions.md` (memoria a largo plazo del repositorio)")
    else:
        for word, label in (("issue", "Issue"), ("pr", "PR"), ("artefacto", "artefactos")):
            if not re.search(rf"\b{word}", instr):
                problems.append(f"Las instrucciones deben decir cuál es la fuente de verdad en: {label}")
    form, errs = _yaml(root, ".github/ISSUE_TEMPLATE/agent-task.yml")
    problems += errs
    if form is not None:
        fields = {f.get("id"): f for f in form.get("body") or [] if isinstance(f, dict)}
        crit = fields.get("acceptance_criteria")
        if not crit:
            problems.append("El formulario necesita un campo con `id: acceptance_criteria`")
        elif not (crit.get("validations") or {}).get("required"):
            problems.append("`acceptance_criteria` debe ser obligatorio (`validations.required: true`)")
    template = _text(root, ".github/pull_request_template.md") or ""
    if not re.search(r"(closes|fixes|resolves) #", template, re.IGNORECASE):
        problems.append("La plantilla de PR debe enlazar el issue (`Closes #`): la PR es el ancla de estado")
    return problems


def check_10(root: Path) -> list[str]:
    wf, errs = _yaml(root, f"{WF}/ci.yml")
    if wf is None:
        return errs
    problems = []
    pr = triggers(wf).get("pull_request")
    if pr is None:
        problems.append("`ci.yml` debe dispararse con `pull_request`")
    elif "paths" in pr:
        problems.append("Sin filtro `paths` en `pull_request`: los checks requeridos deben reportar siempre")
    runs = "\n".join(_runs(j) for j in jobs(wf).values())
    for tool in ("pytest", "ruff"):
        if tool not in runs:
            problems.append(f"Ejecuta `{tool}` en algún job")
    uploads = [s for j in jobs(wf).values() for s in _uses(j, "actions/upload-artifact")]
    if not uploads:
        problems.append("Sube evidencias con `actions/upload-artifact`")
    else:
        days = uploads[0].get("with", {}).get("retention-days")
        limit = RETENTION_MAX_DAYS
        if not isinstance(days, int) or not 1 <= days <= limit:
            problems.append(f"Fija `retention-days` entre 1 y {limit} (la retención por defecto es 90 días)")
    codeql = [j for j in jobs(wf).values() if _uses(j, "github/codeql-action/analyze")]
    if not codeql:
        problems.append("Añade un job de CodeQL (`github/codeql-action/analyze`)")
    elif (codeql[0].get("permissions") or {}).get("security-events") != "write":
        problems.append("El job de CodeQL necesita `permissions: security-events: write`")
    return problems


# ------------------------------------------------------------------------- módulo D


def check_11(root: Path) -> list[str]:
    wf, errs = _yaml(root, f"{WF}/agent-pipeline.yml")
    if wf is None:
        return errs
    problems = []
    js = jobs(wf)
    if "workflow_dispatch" not in triggers(wf):
        problems.append("Debe poder lanzarse con `workflow_dispatch`")
    reader = [n for n, j in js.items() if "risk" in (j.get("outputs") or {})]
    if not reader:
        problems.append("Un job debe exponer el output `risk`, leído del `plan.json`")
    elif not ("jq" in _runs(js[reader[0]]) and "plan.json" in _runs(js[reader[0]])):
        problems.append("Lee el riesgo del `plan.json` (por ejemplo con `jq -r .risk plan.json`)")
    gated = [j for j in js.values() if _env_name(j) == "approval-required"]
    if not gated:
        problems.append("El job que ejecuta riesgo no bajo debe usar `environment: approval-required`")
    elif "!=" not in str(gated[0].get("if", "")) or "low" not in str(gated[0].get("if", "")):
        problems.append("Ese job debe ejecutarse solo si `risk != 'low'`")
    if not any("==" in str(j.get("if", "")) and "low" in str(j.get("if", "")) and _env_name(j) is None for j in js.values()):
        problems.append("Añade el job automático para `risk == 'low'` (sin aprobación)")
    if reader and not all(reader[0] in _needs(j) for j in js.values() if j.get("if")):
        problems.append("Los jobs de aplicar deben depender (`needs:`) del que lee el riesgo")
    return problems


def check_12(root: Path) -> list[str]:
    problems = []
    text = _text(root, ".github/hooks/deny-risky.json")
    if text is None:
        problems.append("Falta `.github/hooks/deny-risky.json`")
    else:
        try:
            hook = json.loads(text)
        except json.JSONDecodeError as exc:
            hook = None
            problems.append(f"`deny-risky.json` no es JSON válido: {exc.msg}")
        if hook is not None:
            if hook.get("hook") != "preToolUse":
                problems.append('El hook debe ser `"hook": "preToolUse"`')
            rules = hook.get("rules") or []
            if not rules or any(r.get("permissionDecision") != "deny" for r in rules):
                problems.append('Cada regla debe tener `"permissionDecision": "deny"`')
            matches = " ".join(str(r.get("match", "")) for r in rules)
            for needle, label in (("sudo", "sudo"), ("rm -rf", "rm -rf"), ("curl", "curl … | bash")):
                if needle not in matches:
                    problems.append(f"Bloquea también `{label}`")
            if "bash" not in matches:
                problems.append("Bloquea la ejecución remota `curl … | bash`")
    mcp = _text(root, ".github/mcp/servers.json")
    if mcp is None:
        problems.append("Falta `.github/mcp/servers.json`")
    else:
        try:
            config = json.loads(mcp)
        except json.JSONDecodeError as exc:
            return problems + [f"`servers.json` no es JSON válido: {exc.msg}"]
        if not (config.get("mcpServers") or config.get("servers")):
            problems.append("Define al menos un servidor en `mcpServers`")
        problems += [f"MCP: {f}" for f in audit_mcp_config(config)]
    return problems


def check_13(root: Path) -> list[str]:
    wf, errs = _yaml(root, f"{WF}/agent-guardrails.yml")
    problems = list(errs)
    if wf is not None:
        trig = triggers(wf)
        for event in ("pull_request", "pull_request_review"):
            if event not in trig:
                problems.append(f"Debe dispararse también con `{event}` (se reevalúa al aprobar)")
        perms = wf.get("permissions") or {}
        if not isinstance(perms, dict) or perms.get("contents") != "read" or "write" in perms.values():
            problems.append("Permisos de solo lectura: `contents: read`, `pull-requests: read`")
        scripts = " ".join(str(s.get("with", {}).get("script", "")) for j in jobs(wf).values() for s in _uses(j, "actions/github-script"))
        for needle, hint in (("listReviews", "lista las reviews de la PR (`pulls.listReviews`)"), ("APPROVED", "exige el estado `APPROVED`"), ("User", "exige que quien aprueba sea una persona (`user.type === 'User'`)")):
            if needle not in scripts:
                problems.append(f"El script debe: {hint}")
        if not any(j.get("name") == "Human approval for agent PRs" for j in jobs(wf).values()):
            problems.append("Nombra el job `Human approval for agent PRs` (será un check requerido)")
    doc = _text(root, "docs/governance-settings.md") or ""
    if not doc:
        problems.append("Falta `docs/governance-settings.md` (registro de los ajustes de GitHub que configuraste)")
    elif len(re.findall(r"^\s*- \[[xX]\]", doc, re.MULTILINE)) < 5:
        problems.append("Marca al menos 5 ajustes como hechos (`- [x]`) en `docs/governance-settings.md`")
    return problems


def check_14(root: Path) -> list[str]:
    wf, errs = _yaml(root, f"{WF}/governance-audit.yml")
    if wf is None:
        return errs
    problems = []
    trig = triggers(wf)
    if "schedule" not in trig:
        problems.append("Programa la auditoría con `schedule:` (cron)")
    if "workflow_dispatch" not in trig:
        problems.append("Permite lanzarla a mano con `workflow_dispatch`")
    perms = wf.get("permissions")
    if not isinstance(perms, dict) or any(v == "write" for v in perms.values()):
        problems.append("La auditoría solo lee: `permissions: contents: read`")
    if not any(_uses(j, "actions/upload-artifact") for j in jobs(wf).values()):
        problems.append("Publica el informe con `actions/upload-artifact`")
    runs = "\n".join(_runs(j) for j in jobs(wf).values())
    if ".github/workflows" not in runs:
        problems.append("El script de auditoría debe inspeccionar `.github/workflows` (p. ej. permisos y checks requeridos)")
    return problems


CHECKS: dict[str, Callable[[Path], list[str]]] = {
    "01": check_01, "02": check_02, "03": check_03, "04": check_04, "05": check_05,
    "06": check_06, "07": check_07, "08": check_08, "09": check_09, "10": check_10,
    "11": check_11, "12": check_12, "13": check_13, "14": check_14,
}
