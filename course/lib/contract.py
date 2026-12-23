"""Contrato de tarea del agente: entradas, salidas y criterios de éxito (unidad 3)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .rules import classify_change


@dataclass
class TaskContract:
    task: str
    inputs: list[str] = field(default_factory=list)  # p. ej. enlace a alerta, issue
    allowed_paths: list[str] = field(default_factory=list)  # prefijos permitidos
    constraints: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)  # plan + PR + evidencias
    success_criteria: list[str] = field(default_factory=list)

    def problems(self) -> list[str]:
        """Huecos que hacen que una tarea esté infraespecificada."""
        found = []
        if not self.inputs:
            found.append("Sin entradas: el agente no sabe de qué alerta/issue parte")
        if not self.allowed_paths:
            found.append("Sin límite de rutas: el radio de impacto no está acotado")
        if not self.outputs:
            found.append("Sin salidas definidas (plan + PR + evidencias)")
        if not self.success_criteria:
            found.append("Sin criterios de éxito verificables")
        elif all(_is_ci_only(c) for c in self.success_criteria):
            found.append(
                "Los criterios solo dicen 'CI pasa': necesario pero no suficiente; "
                "añade la señal de intención (p. ej. vulnerabilidad resuelta)"
            )
        return found

    def is_well_formed(self) -> bool:
        return not self.problems()

    def out_of_scope(self, changed_paths: list[str]) -> list[str]:
        """Rutas modificadas que quedan fuera de allowed_paths."""
        return [p for p in changed_paths if not any(p.startswith(a) for a in self.allowed_paths)]


def _is_ci_only(criterion: str) -> bool:
    text = criterion.lower()
    ci_words = ("ci ", "tests pass", "checks pass", "build pass", "tests pasan", "checks pasan")
    return any(w in text + " " for w in ci_words) and not any(
        w in text for w in ("vulnerab", "alert", "resuelt", "resolved", "scope", "alcance", "rollback")
    )


def remediation_contract() -> TaskContract:
    """Ejemplo canónico del módulo: agente de remediación de dependencias."""
    return TaskContract(
        task="Remediar dependencia vulnerable",
        inputs=["Alerta de seguridad o enlace a issue"],
        allowed_paths=["src/", "requirements"],
        constraints=[
            "Sin cambios de workflows sin revisión de plataforma",
            "Sin secretos nuevos",
            "Sin push directo a main",
        ],
        outputs=["PR con plan estructurado", "Changeset acotado en rama del agente", "Enlaces a evidencias"],
        success_criteria=[
            "Checks requeridos en verde (build/test/lint)",
            "Vulnerabilidad resuelta (versión vulnerable sustituida, incluidas transitivas)",
            "Alcance coherente con la intención: sin ficheros inesperados",
            "Ruta de rollback o escalado registrada para cambios de mayor riesgo",
        ],
    )


def contract_risk(contract: TaskContract) -> str | None:
    """Riesgo máximo de las rutas permitidas (None si no hay rutas)."""
    return classify_change(contract.allowed_paths) if contract.allowed_paths else None

