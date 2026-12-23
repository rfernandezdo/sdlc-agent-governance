"""Carga de reglas y clasificación de riesgo por ruta (unidades 2 y 6 del módulo)."""

from __future__ import annotations

import json
from collections.abc import Iterable
from functools import lru_cache
from pathlib import Path
from typing import Any

RULES_PATH = Path(__file__).resolve().parent / "rules.json"


@lru_cache(maxsize=1)
def load_rules(path: str | None = None) -> dict[str, Any]:
    """Lee governance/rules.json (cacheado)."""
    with open(path or RULES_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def normalize_path(path: str) -> str:
    path = path.replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    return path.lstrip("/")


def _rule_matches(rule: dict[str, str], path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    if "prefix" in rule:
        return path.startswith(rule["prefix"])
    if "suffix" in rule:
        return path.endswith(rule["suffix"])
    if "exact" in rule:
        return path == rule["exact"]
    if "name_prefix" in rule:
        return name.startswith(rule["name_prefix"])
    return False


def classify_path(path: str, rules: dict[str, Any] | None = None) -> str:
    """Riesgo de una ruta: el más alto de todas las reglas que casan; sin match → default_risk."""
    rules = rules or load_rules()
    order = rules["risk_order"]
    path = normalize_path(path)
    matched = [r["risk"] for r in rules["path_rules"] if _rule_matches(r, path)]
    if not matched:
        return rules["default_risk"]
    return max(matched, key=order.index)


def classify_change(paths: Iterable[str], rules: dict[str, Any] | None = None) -> str:
    """Riesgo de un cambio = el de su ruta más arriesgada. Un cambio vacío no se clasifica."""
    rules = rules or load_rules()
    paths = list(paths)
    if not paths:
        raise ValueError("El cambio no contiene rutas")
    order = rules["risk_order"]
    return max((classify_path(p, rules) for p in paths), key=order.index)


def autonomy_for(risk: str, rules: dict[str, Any] | None = None) -> dict[str, Any]:
    rules = rules or load_rules()
    return {"risk": risk, **rules["risk_levels"][risk], "plan_mode": rules["plan_mode"][risk]}
