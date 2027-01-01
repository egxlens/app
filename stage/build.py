#!/usr/bin/env python3
"""Rebuild stage/index.html from snap.json + bars/*.json.

Rule (Ahmed, 1 Jan 2027): two or three consecutive green candles ending on the
last bar, plus either a break of the 10-bar high or a bounce off the 10-bar low
(within 1.5%). Ranked by green count, then move, then liquidity.
The page is a review preview only; it does not touch the live app.
"""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
subprocess.run([sys.executable, "stage/_render.py"], check=True)
