#!/usr/bin/env python3
"""Bump the site version in the three places that must always agree.

usage: python3 scripts/release.py 4.7.676 ["commit message"]

Refuses to run when the three places disagree before the bump, so a broken
state is never carried forward. Prints what it changed and stops before
committing; the caller commits and pushes.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def write(path, text):
    (ROOT / path).write_text(text, encoding="utf-8")


def current():
    ver = json.loads(read("version.json"))["v"]
    m = re.search(r"EGX_VER='([^']+)'", read("index.html"))
    css = re.search(r"app\.css\?v=([0-9.]+)", read("index.html"))
    return ver, (m.group(1) if m else None), (css.group(1) if css else None)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    new = sys.argv[1]
    if not re.fullmatch(r"\d+\.\d+\.\d+", new):
        print(f"bad version {new!r}: expected like 4.7.676")
        return 2
    ver, egx, css = current()
    if not (ver == egx == css):
        print(f"REFUSING: version.json={ver} EGX_VER={egx} app.css?v={css} disagree. Fix them first.")
        return 1
    if new == ver:
        print(f"already on {new}; nothing to bump")
        return 0

    vj = json.loads(read("version.json"))
    vj["v"] = new
    vj["code"] = int(new.split(".")[-1])
    write("version.json", json.dumps(vj, ensure_ascii=False))

    html = read("index.html")
    html = re.sub(r"EGX_VER='[^']+'", f"EGX_VER='{new}'", html)
    html = re.sub(r"app\.css\?v=[0-9.]+", f"app.css?v={new}", html)
    write("index.html", html)

    ver2, egx2, css2 = current()
    ok = ver2 == egx2 == css2 == new
    print(f"{ver} -> {new} | version.json={ver2} EGX_VER={egx2} app.css?v={css2} | {'OK' if ok else 'MISMATCH'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
