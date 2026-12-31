#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stamp index.html asset queries with the version in version.json.

Ahmed's phones were serving an old app.js because index.html kept
?app.js?v=4.7.219 while version.json had moved on. Run this before every
publish: it rewrites app.js?v= and app.css?v= to version.json's "v".
"""
import json, re, sys, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
v = json.loads((root / "version.json").read_text(encoding="utf-8"))["v"]
idx = root / "index.html"
html = idx.read_text(encoding="utf-8")
new, n1 = re.subn(r"app\.js\?v=[0-9.]+", "app.js?v=" + v, html)
new, n2 = re.subn(r"app\.css\?v=[0-9.]+", "app.css?v=" + v, new)
new, n3 = re.subn(r"EGX_VER='[0-9.]+'", "EGX_VER='" + v + "'", new)
if n1 != 1 or n2 != 1 or n3 != 1:
    print("FAIL: expected one app.js, one app.css and one EGX_VER, got", n1, n2, n3)
    sys.exit(1)
idx.write_text(new, encoding="utf-8")
print("stamped app.js, app.css and EGX_VER at v=" + v)
