#!/usr/bin/env python3
"""Selbsttest für tools/pr_zone.py (ohne Netz)."""
import sys
from pr_zone import cache_ok, zone

V = lambda n: f'const CACHE = "apurion-v{n}";'
T = [
    ("kleine Seitenänderung ist grün", not zone([("M", "index.html", 12), ("M", "sw.js", 2)])),
    ("neuer Test ist grün", not zone([("A", "uat/neu_check.js", 40)])),
    ("bestehender Test ist rot", bool(zone([("M", "uat/uat.js", 1)]))),
    ("bestehender Python-Test ist rot", bool(zone([("M", "tools/check_data_test.py", 1)]))),
    ("Workflow ist rot, auch neu", bool(zone([("A", ".github/workflows/x.yaml", 5)]))),
    ("Regeln sind rot", bool(zone([("M", "AGENTS.md", 1)]))),
    ("Ampel selbst ist rot", bool(zone([("M", "tools/pr_zone.py", 1)]))),
    ("Modell ist rot", bool(zone([("M", "forecast_model.py", 1)]))),
    ("Löschen ist rot", bool(zone([("D", "img/a.png", 0)]))),
    ("grosse Änderung ist rot", bool(zone([("M", "index.html", 201)]))),
    ("grosse Datendatei allein ist grün", not zone([("M", "data/demo.json", 5000)])),
    ("Cache: Seite ohne Erhöhung fällt durch", not cache_ok(["index.html"], V(158), V(158))),
    ("Cache: Seite mit Erhöhung ok", cache_ok(["index.html"], V(158), V(159))),
    ("Cache: ohne Seite egal", cache_ok(["tools/x.py"], V(158), V(158))),
]
bad = [n for n, ok in T if not ok]
for n, ok in T:
    print("PASS" if ok else "FAIL", n)
sys.exit(1 if bad else 0)
