"""Motor del curso al estilo GitHub Skills.

Estado: un issue etiquetado `course` cuyo cuerpo lleva el marcador `<!-- course-step: NN -->`.

    python -m course.engine start   # crea el issue con el paso 1 si no existe
    python -m course.engine check   # valida el paso actual; si pasa, avanza

Lo ejecuta .github/workflows/course.yml en cada push a main. Usa la CLI `gh` (ya instalada
en los runners) con el GITHUB_TOKEN del workflow.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Protocol

import yaml

from .checks import CHECKS

COURSE_DIR = Path(__file__).resolve().parent
ROOT = COURSE_DIR.parent
MARKER = re.compile(r"<!--\s*course-step:\s*(\w+)\s*-->")
STATUS_TAG = "<!-- course-status -->"
TITLE = "Curso: gobernanza de agentes de IA en el SDLC con GitHub"
LABEL = "course"


class Gh(Protocol):
    def find_issue(self) -> dict | None: ...
    def create_issue(self, title: str, body: str) -> int: ...
    def set_body(self, number: int, body: str) -> None: ...
    def upsert_status(self, number: int, body: str) -> None: ...
    def comment(self, number: int, body: str) -> None: ...
    def close(self, number: int) -> None: ...


class GhCli:
    """Cliente real basado en la CLI `gh`."""

    def _run(self, *args: str, stdin: str | None = None) -> str:
        done = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True, encoding="utf-8", check=True)
        return done.stdout

    def find_issue(self) -> dict | None:
        out = self._run("issue", "list", "--label", LABEL, "--state", "all", "--json", "number,body,state", "--limit", "1")
        items = json.loads(out or "[]")
        return items[0] if items else None

    def create_issue(self, title: str, body: str) -> int:
        self._run("label", "create", LABEL, "--force", "--color", "1f6feb", "--description", "Issue del curso")
        url = self._run("issue", "create", "--title", title, "--label", LABEL, "--body-file", "-", stdin=body).strip()
        return int(url.rsplit("/", 1)[-1])

    def set_body(self, number: int, body: str) -> None:
        self._run("issue", "edit", str(number), "--body-file", "-", stdin=body)

    def upsert_status(self, number: int, body: str) -> None:
        raw = self._run("api", f"repos/{{owner}}/{{repo}}/issues/{number}/comments", "--paginate", "--jq",
                        f'[.[] | select(.body | contains("{STATUS_TAG}")) | .id] | first // empty')
        existing = raw.strip().splitlines()[0] if raw.strip() else ""
        payload = json.dumps({"body": body})
        if existing:
            self._run("api", "-X", "PATCH", f"repos/{{owner}}/{{repo}}/issues/comments/{existing}", "--input", "-", stdin=payload)
        else:
            self.comment(number, body)

    def comment(self, number: int, body: str) -> None:
        self._run("issue", "comment", str(number), "--body-file", "-", stdin=body)

    def close(self, number: int) -> None:
        self._run("issue", "close", str(number))


def load_steps() -> list[dict]:
    return yaml.safe_load((COURSE_DIR / "steps.yml").read_text(encoding="utf-8"))["steps"]


def step_markdown(step: dict) -> str:
    return (COURSE_DIR / "steps" / f"{step['id']}-{step['slug']}.md").read_text(encoding="utf-8")


def progress_bar(index: int, total: int) -> str:
    return "▰" * index + "▱" * (total - index) + f"  {index}/{total} pasos superados"


def render_issue(steps: list[dict], index: int) -> str:
    step = steps[index]
    return (
        f"<!-- course-step: {step['id']} -->\n"
        f"**Progreso:** {progress_bar(index, len(steps))}\n\n"
        f"**{step['module']}**\n\n"
        f"{step_markdown(step)}"
    )


def current_step_id(body: str) -> str | None:
    match = MARKER.search(body or "")
    return match.group(1) if match else None


def start(gh: Gh, steps: list[dict]) -> int:
    issue = gh.find_issue()
    if issue:
        print(f"El curso ya existe (#{issue['number']})")
        return issue["number"]
    number = gh.create_issue(TITLE, render_issue(steps, 0))
    print(f"Curso creado en el issue #{number}")
    return number


def check(gh: Gh, steps: list[dict], root: Path = ROOT) -> str:
    """Valida el paso actual. Devuelve 'created' | 'failed' | 'advanced' | 'graduated' | 'closed'."""
    issue = gh.find_issue()
    if not issue:
        start(gh, steps)
        return "created"
    if issue.get("state", "").lower() == "closed":
        return "closed"
    number = issue["number"]
    step_id = current_step_id(issue["body"])
    ids = [s["id"] for s in steps]
    if step_id not in ids:
        raise SystemExit("El issue del curso no tiene un marcador `course-step` válido")
    index = ids.index(step_id)
    step = steps[index]
    problems = CHECKS[step["id"]](root)
    if problems:
        lines = "\n".join(f"- {p}" for p in problems)
        gh.upsert_status(number, f"{STATUS_TAG}\n❌ **Paso {step['id']} todavía no está listo** — {step['title']}\n\n{lines}\n\n"
                                 "Corrige y haz *push* (o fusiona la PR) en `main`; lo vuelvo a comprobar.")
        print(f"Paso {step['id']}: {len(problems)} problema(s)")
        return "failed"
    if index + 1 == len(steps):
        gh.upsert_status(number, f"{STATUS_TAG}\n✅ **Paso {step['id']} superado.**")
        gh.set_body(number, f"<!-- course-step: {step['id']} -->\n**Progreso:** {progress_bar(len(steps), len(steps))}\n\n"
                            f"{(COURSE_DIR / 'graduation.md').read_text(encoding='utf-8')}")
        gh.close(number)
        print("Curso completado")
        return "graduated"
    gh.upsert_status(number, f"{STATUS_TAG}\n✅ **Paso {step['id']} superado** — {step['title']}. Sigue con el paso {steps[index + 1]['id']}.")
    gh.set_body(number, render_issue(steps, index + 1))
    print(f"Paso {step['id']} superado; ahora el {steps[index + 1]['id']}")
    return "advanced"


def main(argv: list[str]) -> int:
    command = argv[0] if argv else "check"
    steps = load_steps()
    gh = GhCli()
    if command == "start":
        start(gh, steps)
    elif command == "check":
        check(gh, steps)
    else:
        print("Uso: python -m course.engine [start|check]")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
