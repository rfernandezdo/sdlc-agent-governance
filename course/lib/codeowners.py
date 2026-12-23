"""Enrutado de reviews con CODEOWNERS (unidad 5).

Implementa el subconjunto de la sintaxis que usa este repo: `*`, `*.ext`, `/dir/`,
`dir/subdir/` y rutas con comodines. La última regla que casa gana, como en GitHub.
"""

from __future__ import annotations

import re
from pathlib import Path

from .rules import normalize_path


def parse_codeowners(text: str) -> list[tuple[str, list[str]]]:
    rules = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        pattern, *owners = line.split()
        rules.append((pattern, owners))
    return rules


def _to_regex(pattern: str) -> re.Pattern[str]:
    anchored = pattern.startswith("/") or ("/" in pattern.rstrip("/"))
    is_dir = pattern.endswith("/")
    core = pattern.strip("/")
    body = ""
    i = 0
    while i < len(core):
        c = core[i]
        if core[i : i + 2] == "**":
            body += ".*"
            i += 2
            continue
        body += "[^/]*" if c == "*" else re.escape(c)
        i += 1
    prefix = "^" if anchored else r"^(?:.*/)?"
    # `dir/` casa todo su contenido; sin barra final casa el fichero o el directorio.
    suffix = "/.*$" if is_dir else "(?:/.*)?$"
    return re.compile(prefix + body + suffix)


def owners_for(path: str, rules: list[tuple[str, list[str]]]) -> list[str]:
    path = normalize_path(path)
    result: list[str] = []
    for pattern, owners in rules:
        if _to_regex(pattern).match(path):
            result = owners
    return result


def required_reviewers(paths: list[str], rules: list[tuple[str, list[str]]]) -> dict[str, list[str]]:
    """{propietario: [rutas que le corresponden]} para un conjunto de cambios."""
    routed: dict[str, list[str]] = {}
    for path in paths:
        for owner in owners_for(path, rules):
            routed.setdefault(owner, []).append(path)
    return routed


def load_codeowners(path: str | Path) -> list[tuple[str, list[str]]]:
    return parse_codeowners(Path(path).read_text(encoding="utf-8"))
