#!/usr/bin/env python3
"""Verlauf des Steuerfusses je Gemeinde für das Blatt «Steuerfuss» der Gemeindeseite (index.html lädt es erst beim Antippen).
-> data/steuer_zh.json, data/steuer_ag.json  {"meta": {"y0", "y1", "med", "canton"?}, "m": {BFS: [Wert je Jahr ab y0, null = keine Angabe]}}

Zürich: data/zh.json Feld «tax» (update-data.py, monatlich). Aargau: data/ag_tax_hist.json (ESTV, tools/probe_estv_tax.py) und das laufende
Jahr aus data/ag_tax.json (Liste des Kantons), damit der letzte Wert immer der angezeigte ist. Läuft am Schluss von build_demo.py und
build_demo_ag.py mit, ohne Netz. Jahre, die in der Quelle einmal fehlen, bleiben aus der bisherigen Datei erhalten.
Fusionierte Gemeinden beginnen mit dem ersten Jahr der heutigen Gemeinde, es wird nichts zurückgerechnet."""
import json, os
from statistics import median

HERE = os.path.dirname(os.path.abspath(__file__))


def compact(src, old=None, canton=None):
    """src: {BFS: {Jahr: Wert}}; old: bisherige Ausgabe (fehlende Jahre daraus ergänzen); canton: {Jahr: Kantonssteuerfuss}"""
    n = lambda v: int(v) if v == int(v) else v
    s = {b: {int(y): n(v) for y, v in t.items()} for b, t in src.items()}
    if old:
        for b, l in old["m"].items():
            for i, v in enumerate(l):
                if b in s and v is not None:
                    s[b].setdefault(old["meta"]["y0"] + i, v)
    ys = [y for t in s.values() for y in t]
    yrs = range(min(ys), max(ys) + 1)
    meta = {"y0": yrs[0], "y1": yrs[-1], "med": [n(median([t[y] for t in s.values() if y in t])) for y in yrs]}
    if canton:
        meta["canton"] = [canton.get(str(y)) for y in yrs]
    return {"meta": meta, "m": {b: [s[b].get(y) for y in yrs] for b in sorted(s, key=int)}}


def build(kt, base=os.path.join(HERE, "data")):
    load = lambda f: json.load(open(os.path.join(base, f), encoding="utf-8"))
    out, canton = os.path.join(base, f"steuer_{kt}.json"), None
    if kt == "zh":
        src = load("zh.json")["tax"]
    else:
        h, now = load("ag_tax_hist.json"), load("ag_tax.json")
        y = str(now["year"])
        src = {b: {**h["m"].get(b, {}), y: v} for b, v in now["m"].items() if v is not None}
        canton = {**h["canton"], y: now["canton"]}
    try:
        old = load(f"steuer_{kt}.json")
    except (FileNotFoundError, ValueError):
        old = None
    d = compact(src, old, canton)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(d, fh, separators=(",", ":"))
    print(f"steuer_{kt}: {len(d['m'])} Gemeinden, {d['meta']['y0']}–{d['meta']['y1']}")


if __name__ == "__main__":
    build("zh")
    build("ag")
