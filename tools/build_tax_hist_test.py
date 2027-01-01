#!/usr/bin/env python3
"""Selbsttest für build_tax_hist.py: Fusionen behalten ihre Lücke, alte Jahre gehen bei einem neuen Lauf nicht verloren, Dateien sind aktuell."""
import json, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from build_tax_hist import build, compact  # noqa: E402

a = compact({"1": {"2020": 100.0, "2021": 98.0}, "2": {"2021": 110}})
assert a == {"meta": {"y0": 2020, "y1": 2021, "med": [100, 104]}, "m": {"1": [100, 98], "2": [None, 110]}}, a
# Quelle liefert nur noch das neue Jahr und eine Korrektur: alte Jahre bleiben, neue Werte gewinnen, verschwundene Gemeinde fällt weg
b = compact({"1": {"2021": 97, "2022": 96}}, a)
assert b["m"] == {"1": [100, 97, 96]} and b["meta"]["y0"] == 2020, b

tmp = tempfile.mkdtemp()
try:
    for f in ("zh.json", "ag_tax.json", "ag_tax_hist.json", "steuer_zh.json", "steuer_ag.json"):
        shutil.copy(os.path.join(ROOT, "data", f), tmp)
    R = lambda d, f: json.load(open(os.path.join(d, f), encoding="utf-8"))
    for kt in ("zh", "ag"):
        build(kt, tmp)
        assert R(tmp, f"steuer_{kt}.json") == R(os.path.join(ROOT, "data"), f"steuer_{kt}.json"), f"steuer_{kt}.json ist nicht aktuell: python build_tax_hist.py"
    d = R(tmp, "steuer_ag.json")
    assert d["m"]["4324"].index(next(v for v in d["m"]["4324"] if v)) == 2022 - d["meta"]["y0"]
    assert d["zu"]["4095"] == [[2020, "Schinznach-Bad"], [2026, "Villnachern"]] and len(d["zu"]) == 8 and None not in d["m"]["4095"]
    # neues Jahr nur in der Liste des Kantons
    n = R(tmp, "ag_tax.json"); n["year"] += 1
    json.dump(n, open(os.path.join(tmp, "ag_tax.json"), "w"))
    build("ag", tmp)
    assert R(tmp, "steuer_ag.json")["meta"]["y1"] == n["year"]
finally:
    shutil.rmtree(tmp)
print("ok")
