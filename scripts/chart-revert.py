#!/usr/bin/env python3
"""Restore ONLY the chart drawing function in app.js from a git revision.

usage: python3 scripts/chart-revert.py <git-rev> [--write]

The chart lives inside the single app.js bundle, so a normal `git checkout`
of app.js drags the whole site back with it. This script copies just the
chart component's source span out of <git-rev>:app.js and splices it into the
working app.js, leaving every other part of the file untouched.

Without --write it only reports the span it found, so it can be dry-run first.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKER = 'className:"egx-chart"'


def span(text, marker=MARKER):
    """Return (start, end) of the function that contains `marker`."""
    m = text.find(marker)
    if m < 0:
        raise SystemExit(f"marker {marker} not found")
    starts = [x.start() for x in re.finditer(r"function\s+[A-Za-z0-9_$]*\s*\(", text) if x.start() < m]
    for st in reversed(starts):
        # skip the parameter list, then take the body brace
        paren = text.find("(", st)
        depth = 0
        body = None
        for i in range(paren, min(len(text), m + 1)):
            if text[i] == "(":
                depth += 1
            elif text[i] == ")":
                depth -= 1
                if depth == 0:
                    body = text.find("{", i)
                    break
        if body is None or body > m:
            continue
        depth = 0
        for i in range(body, len(text)):
            c = text[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    if i > m:
                        return st, i + 1
                    break
    raise SystemExit("could not bracket the chart function")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    rev = sys.argv[1]
    write = "--write" in sys.argv
    old_src = subprocess.run(["git", "show", f"{rev}:app.js"], cwd=ROOT, capture_output=True, text=True)
    if old_src.returncode != 0:
        raise SystemExit(f"git show {rev}:app.js failed: {old_src.stderr.strip()[:200]}")
    old = old_src.stdout
    cur = (ROOT / "app.js").read_text(encoding="utf-8")
    a0, b0 = span(old)
    a1, b1 = span(cur)
    block = old[a0:b0]
    print(f"source {rev}: chart function {b0 - a0} chars")
    print(f"current : chart function {b1 - a1} chars")
    if block == cur[a1:b1]:
        print("identical — nothing to do")
        return 0
    out = cur[:a1] + block + cur[b1:]
    if not write:
        print(f"would replace {b1 - a1} chars with {len(block)} chars (dry run; pass --write)")
        return 0
    (ROOT / "app.js").write_text(out, encoding="utf-8")
    print(f"app.js updated: chart function taken from {rev}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
