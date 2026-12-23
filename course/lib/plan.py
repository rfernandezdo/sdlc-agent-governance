"""Plan estructurado en la PR y plan gate (unidades 4 y 5).

El ejemplo del módulo solo comprueba que exista el fichero de plantilla. Aquí se
valida el *contenido* de la descripción de la PR: cada sección obligatoria debe
existir y no estar vacía ni con marcadores de relleno.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .rules import load_rules

_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_HEADING = re.compile(r"^\s{0,3}#{2,6}\s+(.*?)\s*#*\s*$")


def parse_sections(body: str) -> dict[str, str]:
    """Divide un markdown por encabezados (##..######) en {título normalizado: contenido}."""
    body = _COMMENT.sub("", body or "")
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in body.splitlines():
        match = _HEADING.match(line)
        if match:
            current = match.group(1).strip().lower()
            sections.setdefault(current, [])
        elif current is not None:
            sections[current].append(line)
    return {title: "\n".join(lines).strip() for title, lines in sections.items()}


def _is_placeholder(text: str, placeholders: list[str]) -> bool:
    cleaned = re.sub(r"[\s>*_`-]+", " ", text).strip().lower()
    cleaned = re.sub(r"^\d+[.)]\s*", "", cleaned).strip()
    # Casillas sin contenido propio ("[ ] ") no cuentan como plan.
    cleaned = re.sub(r"\[[ xX]\]", "", cleaned).strip()
    return cleaned == "" or cleaned in placeholders


@dataclass
class PlanReport:
    missing: list[str] = field(default_factory=list)
    empty: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.missing and not self.empty

    def message(self) -> str:
        if self.ok:
            return "Plan completo"
        parts = []
        if self.missing:
            parts.append("secciones ausentes: " + ", ".join(self.missing))
        if self.empty:
            parts.append("secciones vacías o con relleno: " + ", ".join(self.empty))
        return "Plan incompleto — " + "; ".join(parts)


def check_plan(body: str) -> PlanReport:
    rules = load_rules()
    sections = parse_sections(body)
    report = PlanReport()
    for name in rules["plan_required_sections"]:
        key = name.lower()
        # Acepta "Risks" y "Risks and mitigations": el encabezado empieza por el nombre.
        title = next((t for t in sections if t == key or t.startswith(key + " ")), None)
        if title is None:
            report.missing.append(name)
        elif _is_placeholder(sections[title], rules["plan_placeholders"]):
            report.empty.append(name)
    return report


def plan_mode_for(risk: str) -> str:
    """'plan_first' (opción A) o 'plan_plus_execution' (opción B) según riesgo."""
    return load_rules()["plan_mode"][risk]


def can_write_code(plan_mode: str, plan_approved: bool) -> bool:
    """En plan-first no se genera código hasta que la persona aprueba el plan."""
    return plan_mode == "plan_plus_execution" or plan_approved
