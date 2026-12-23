"""Demo de consola (~5 min): un agente de remediación recorre todos los controles.

    python -m course.lib.demo

Es una simulación determinista: sirve para enseñar *dónde actúa cada control*,
no para demostrar la calidad de ningún modelo.
"""

from __future__ import annotations

import json

from . import (
    IterationPolicy,
    can_write_code,
    evaluate_change,
    evaluate_hooks,
    plan_mode_for,
    remediation_contract,
)

GOOD_PLAN = """## Plan
### Goal
Sustituir Flask 3.0.0 (alerta GHSA-demo) por una versión corregida.
### Scope
requirements.txt y src/ si cambia la API.
### Steps
1. Crear rama agent/fix-flask
2. Subir versión y regenerar dependencias
3. Abrir PR con evidencias
### Success criteria
- [ ] Checks requeridos en verde
- [ ] La alerta de seguridad queda resuelta
### Risks
Cambio de comportamiento menor; mitigado con tests.
### Rollback
Revertir el commit del PR.
"""


def title(text: str) -> None:
    print(f"\n=== {text} ===")


def show(data: object) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def main() -> None:
    title("1. Contrato de tarea (inputs / outputs / criterios)")
    contract = remediation_contract()
    print("Problemas del contrato:", contract.problems() or "ninguno")
    print("Fuera de alcance si toca infra/:", contract.out_of_scope(["requirements.txt", "infra/main.tf"]))

    title("2. Riesgo y modo de planificación")
    paths = ["requirements.txt", "src/app.py"]
    print("Modo para src/ + deps:", plan_mode_for("medium"))
    print("Modo para .github/workflows/:", plan_mode_for("high"))
    print("¿Puede escribir código en plan-first sin aprobar?", can_write_code("plan_first", False))

    title("3. PR sin plan frente a PR con plan")
    show(evaluate_change(paths, pr_body="Arreglo rápido", checks_passed=True, reviews=1)["blockers"])
    result = evaluate_change(paths, pr_body=GOOD_PLAN, checks_passed=True, reviews=1)
    print("mergeable:", result["mergeable"], "| reviewers por CODEOWNERS:", result["required_owner_reviews"])

    title("4. El mismo agente toca un workflow y un despliegue a producción")
    show(
        evaluate_change(
            [".github/workflows/cd.yml", "deploy/production/values.yaml"],
            pr_body=GOOD_PLAN,
            checks_passed=True,
            reviews=2,
        )
    )

    title("5. Iteración segura: el mismo check falla dos veces")
    policy = IterationPolicy()
    show(policy.record_failure("test", "pin a 3.0.3", "https://github.com/org/repo/actions/runs/1"))
    show(policy.record_failure("test", "relajar assert", "https://github.com/org/repo/actions/runs/2"))

    title("6. Hooks pre-tool-use (no dependen del modelo)")
    show(evaluate_hooks("shell", "git push origin main"))
    show(evaluate_hooks("shell", "pytest -q"))


if __name__ == "__main__":
    main()
