"""Genera course/concepts/index.html incrustando las reglas y el CODEOWNERS del repo.

    python course/concepts/build.py          # regenera
    python course/concepts/build.py --check  # falla si index.html está desfasado

Así el tutorial y los tests de src/governance leen exactamente las mismas reglas.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "course" / "concepts" / "index.template.html"
OUTPUT = ROOT / "course" / "concepts" / "index.html"


def render() -> str:
    rules = json.loads((ROOT / "course" / "lib" / "rules.json").read_text(encoding="utf-8"))
    owners = (ROOT / "course" / "solutions" / "02-codeowners" / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
    # `</` se escapa para que ningún valor pueda cerrar el <script> que lo contiene.
    rules_js = json.dumps(rules, ensure_ascii=False).replace("</", "<\\/")
    owners_js = json.dumps(owners, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8")
    for marker, value in (("/*__RULES__*/null", rules_js), ("/*__CODEOWNERS__*/\"\"", owners_js)):
        if marker not in html:
            raise SystemExit(f"Falta el marcador {marker} en la plantilla")
        html = html.replace(marker, value)
    return html


def main() -> int:
    html = render()
    if "--check" in sys.argv:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != html:
            print("course/concepts/index.html está desfasado: ejecuta python course/concepts/build.py")
            return 1
        print("course/concepts/index.html está al día")
        return 0
    OUTPUT.write_text(html, encoding="utf-8", newline="\n")
    print(f"Generado {OUTPUT.relative_to(ROOT)} ({len(html):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
