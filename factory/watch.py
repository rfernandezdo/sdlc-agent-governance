"""Software factory del curso: detecta novedades y abre issues de actualización.

    python -m factory.watch            # crea issues
    python -m factory.watch --dry-run  # solo muestra qué haría

Fuentes (ver factory/sources.yml):
  * changelog de GitHub (RSS) filtrado por temas que enseña el curso,
  * catálogo de Microsoft Learn (`last_modified` de los módulos del path),
  * versiones de las actions usadas en course/solutions (major más nueva).

Decisión de diseño: la detección es determinista (sin LLM) y el resultado es siempre un
*issue* revisable. Un agente solo interviene después, y solo si una persona lo asigna.
"""

from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Callable, Protocol

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = Path(__file__).with_name("sources.yml")
LABEL = "course-update"
MARKER = "<!-- factory-item: {id} -->"
MARKER_RE = re.compile(r"<!--\s*factory-item:\s*(\S+)\s*-->")
USES_RE = re.compile(r"uses:\s*([\w.-]+/[\w.-]+)(?:/[\w./-]+)?@([\w.-]+)")
STEP_DIR_RE = re.compile(r"^(\d{2})-")


@dataclass
class Finding:
    id: str
    kind: str  # changelog | learn | action
    title: str
    url: str
    summary: str
    steps: list[str]
    detail: str = ""

    @property
    def labels(self) -> list[str]:
        return [LABEL, "lights-on", f"source:{self.kind}", *[f"step-{s}" for s in self.steps]]


# --------------------------------------------------------------------------- E/S externa


class Fetcher(Protocol):
    def text(self, url: str) -> str: ...
    def json(self, url: str) -> dict: ...
    def latest_release(self, repo: str) -> str | None: ...


class NetFetcher:
    """Red real. User-Agent genérico: no se envía ningún dato del usuario ni del proyecto."""

    def text(self, url: str) -> str:
        req = urllib.request.Request(url, headers={"User-Agent": "course-factory"})
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - URLs de sources.yml
            return resp.read().decode("utf-8")

    def json(self, url: str) -> dict:
        return json.loads(self.text(url))

    def latest_release(self, repo: str) -> str | None:
        done = subprocess.run(
            ["gh", "api", f"repos/{repo}/releases/latest", "--jq", ".tag_name"],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        return done.stdout.strip() or None if done.returncode == 0 else None


class Gh(Protocol):
    def existing_ids(self) -> set[str]: ...
    def create_issue(self, title: str, body: str, labels: list[str]) -> str: ...


class GhCli:
    def _run(self, *args: str, stdin: str | None = None) -> str:
        done = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True, encoding="utf-8", check=True)
        return done.stdout

    def existing_ids(self) -> set[str]:
        out = self._run("issue", "list", "--label", LABEL, "--state", "all", "--limit", "500", "--json", "body")
        return {m for issue in json.loads(out or "[]") for m in MARKER_RE.findall(issue["body"] or "")}

    def create_issue(self, title: str, body: str, labels: list[str]) -> str:
        for label in labels:
            self._run("label", "create", label, "--force", "--color", "1f6feb" if label == LABEL else "ededed")
        args = ["issue", "create", "--title", title, "--body-file", "-"]
        for label in labels:
            args += ["--label", label]
        return self._run(*args, stdin=body).strip()


# --------------------------------------------------------------------------- parsers


def strip_html(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()


def parse_feed(xml_text: str) -> list[dict]:
    items = []
    for node in ET.fromstring(xml_text).iter("item"):
        raw_date = node.findtext("pubDate")
        date = parsedate_to_datetime(raw_date) if raw_date else None
        items.append({
            "guid": (node.findtext("guid") or node.findtext("link") or "").strip(),
            "title": strip_html(node.findtext("title") or ""),
            "link": (node.findtext("link") or "").strip(),
            "date": date,
            "summary": strip_html(node.findtext("description") or "")[:400],
        })
    return items


def match_steps(text: str, topics: list[dict]) -> tuple[list[str], list[str]]:
    """(pasos, palabras clave que han coincidido). Coincidencia por palabra completa."""
    low = text.lower()
    steps: set[str] = set()
    hits: list[str] = []
    for topic in topics:
        for kw in topic["keywords"]:
            if re.search(rf"(?<![\w-]){re.escape(kw.lower())}(?![\w-])", low):
                steps.update(topic["steps"])
                hits.append(kw)
    return sorted(steps), hits


def _major(tag: str) -> int | None:
    m = re.match(r"^v?(\d+)(?:[.\-]|$)", tag or "")
    return int(m.group(1)) if m else None


# --------------------------------------------------------------------------- detectores


def changelog_findings(items: list[dict], cfg: dict, now: datetime) -> list[Finding]:
    since = now - timedelta(days=cfg["lookback_days"])
    found = []
    for item in items:
        if item["date"] is None or item["date"] < since:
            continue
        if any(phrase.lower() in item["title"].lower() for phrase in cfg["changelog"].get("ignore", [])):
            continue
        steps, hits = match_steps(f"{item['title']} {item['summary']}", cfg["changelog"]["topics"])
        if steps:
            found.append(Finding(
                id=f"changelog:{item['guid']}", kind="changelog", title=item["title"], url=item["link"],
                summary=item["summary"], steps=steps,
                detail=f"Publicado: {item['date']:%Y-%m-%d}. Coincidencias: {', '.join(sorted(set(hits)))}.",
            ))
    return found


def learn_findings(catalog: dict, cfg: dict) -> list[Finding]:
    by_uid = {m["uid"]: m for m in catalog.get("modules", [])}
    found = []
    for ref in cfg["learn"]["modules"]:
        module = by_uid.get(ref["uid"])
        if module is None:
            found.append(Finding(
                id=f"learn-missing:{ref['uid']}", kind="learn", title=f"Módulo de Learn no encontrado: {ref['uid']}",
                url="https://learn.microsoft.com/en-us/training/", summary="El módulo ya no aparece en el catálogo.",
                steps=ref["steps"], detail="Puede haberse renombrado, movido o retirado. Revisa el enlace en los pasos afectados.",
            ))
            continue
        modified = datetime.fromisoformat(module["last_modified"])
        baseline = datetime.fromisoformat(ref["baseline"])
        if modified > baseline:
            found.append(Finding(
                id=f"learn:{ref['uid']}:{module['last_modified']}", kind="learn",
                title=f"Learn actualizó «{module['title']}»", url=module["url"].split("?")[0],
                summary=f"Última modificación {module['last_modified']} (baseline del curso: {ref['baseline']}).",
                steps=ref["steps"],
                detail="Relee el módulo, compara con los pasos afectados y, al actualizar, sube `baseline` en `factory/sources.yml`.",
            ))
    return found


def action_findings(root: Path, cfg: dict, latest: Callable[[str], str | None]) -> list[Finding]:
    scan = root / cfg["actions"]["scan"]
    usage: dict[str, dict[str, set]] = {}  # repo -> {"majors": {...}, "steps": {...}}
    for path in sorted(scan.rglob("*.yml")):
        step = next((m.group(1) for part in path.relative_to(scan).parts if (m := STEP_DIR_RE.match(part))), None)
        for repo, ref in USES_RE.findall(path.read_text(encoding="utf-8")):
            major = _major(ref)
            if major is None:  # SHA u otra referencia: no comparable
                continue
            entry = usage.setdefault(repo, {"majors": set(), "steps": set()})
            entry["majors"].add(major)
            if step:
                entry["steps"].add(step)
    found = []
    for repo, entry in sorted(usage.items()):
        tag = latest(repo)
        newest = _major(tag) if tag else None
        if newest is not None and newest > max(entry["majors"]):
            used = ", ".join(f"v{m}" for m in sorted(entry["majors"]))
            found.append(Finding(
                id=f"action:{repo}:v{newest}", kind="action", title=f"`{repo}` tiene una versión mayor nueva (v{newest})",
                url=f"https://github.com/{repo}/releases", summary=f"Las soluciones usan {used}; la última release es {tag}.",
                steps=sorted(entry["steps"]),
                detail="Revisa las notas de la release (breaking changes) y actualiza las soluciones; los tests de `course/tests` deben seguir en verde.",
            ))
    return found


# --------------------------------------------------------------------------- issue


def render_issue(f: Finding) -> tuple[str, str]:
    steps = ", ".join(f"[{s}](course/steps) (`course/checks.py::check_{s}`)" for s in f.steps) or "_sin determinar_"
    body = f"""{MARKER.format(id=f.id)}
**Fuente:** {f.kind} · {f.url}

## Qué ha cambiado
{f.title}

{f.summary}

{f.detail}

## Pasos del curso que podrían verse afectados
{steps}

> Clasificación automática por palabras clave: **confírmala** antes de actuar.

## Criterios de aceptación
- [ ] Se ha leído la fuente y se ha decidido si afecta al curso (si no, cerrar el issue con un comentario).
- [ ] Texto del paso (`course/steps/*.md`), validador (`course/checks.py`) y solución (`course/solutions/`) coherentes entre sí.
- [ ] `ruff check --isolated .` y `pytest -q tests course/tests` en verde.
- [ ] Si la fuente es un módulo de Learn: `baseline` actualizado en `factory/sources.yml`.

## Plan de marcha atrás
Revertir la PR. El curso en las copias ya creadas no cambia (cada copia es independiente).

## Impacto en seguridad y permisos
Cualquier cambio en workflows, permisos o `.github/` requiere revisión humana; no asignar a un agente sin revisar el plan.
"""
    return f"📚 Actualización del curso: {f.title}", body


# --------------------------------------------------------------------------- orquestación


def collect(cfg: dict, fetcher: Fetcher, root: Path, now: datetime) -> list[Finding]:
    findings: list[Finding] = []
    findings += changelog_findings(parse_feed(fetcher.text(cfg["changelog"]["feed"])), cfg, now)
    findings += learn_findings(fetcher.json(cfg["learn"]["catalog"]), cfg)
    findings += action_findings(root, cfg, fetcher.latest_release)
    return findings


def run(cfg: dict, fetcher: Fetcher, gh: Gh, root: Path = ROOT, dry_run: bool = False, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    findings = collect(cfg, fetcher, root, now)
    known = gh.existing_ids()
    new = [f for f in findings if f.id not in known]
    limit = cfg["max_issues_per_run"]
    to_create, deferred = new[:limit], new[limit:]
    created = []
    for finding in to_create:
        title, body = render_issue(finding)
        created.append(f"(dry-run) {title}" if dry_run else gh.create_issue(title, body, finding.labels))
    return {"found": len(findings), "already_known": len(findings) - len(new), "created": created,
            "deferred": [f.title for f in deferred]}


def summary_markdown(result: dict, dry_run: bool) -> str:
    lines = ["## Factory del curso" + (" (dry-run)" if dry_run else ""),
             f"- Novedades detectadas: **{result['found']}** · ya conocidas: {result['already_known']} · issues creados: **{len(result['created'])}**"]
    lines += [f"  - {c}" for c in result["created"]]
    if result["deferred"]:
        lines.append(f"- Aplazadas por el tope por ejecución ({len(result['deferred'])}):")
        lines += [f"  - {t}" for t in result["deferred"]]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    result = run(cfg, NetFetcher(), GhCli(), dry_run=dry)
    text = summary_markdown(result, dry)
    print(text)
    if summary_file := os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(summary_file).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
