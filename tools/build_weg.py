#!/usr/bin/env python3
"""Daten für die Testseite weg.html: data/weg.json aus data/demo.json, data/forecast.json und data/rates.json (keine neue Quelle).
python3 tools/build_weg.py"""
import json, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def main():
    load = lambda n: json.load(open(os.path.join(ROOT, n + ".json"), encoding="utf-8"))
    demo, fc, rates = load("demo"), load("forecast"), load("rates")
    assert fc["years"] == [2026, 2027, 2028, 2029, 2030, 2031]
    towns = {}
    for k, m in demo["m"].items():
        f, t = fc["m"].get(k, {}), {"n": m["n"], "tax": m["tax"], "s": demo["shapes"][k]}
        # [Preisniveau heute, 1 = wenige Verkäufe, Prognose mittel/tief/hoch für 2027-2031 als Vielfaches von heute]; ohne Preis bleibt die Gemeinde grau
        for a in ("etw", "efh"):
            if f.get(a) and f[a].get("now"):
                now = f[a]["now"]
                t[a] = [round(now), 1 if f[a].get("thin") else 0] + [[round(x / now, 4) for x in f[a][sc][1:]] for sc in ("base", "low", "high")]
        towns[k] = t
    out = {"asOf": fc["asOf"], "fix10": rates["fix10"], "map": [demo["meta"]["map"]["w"], demo["meta"]["map"]["h"]], "m": towns}
    with open(os.path.join(ROOT, "weg.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(len(towns), "Gemeinden;", sum("etw" in t for t in towns.values()), "mit Wohnungspreis,", sum("efh" in t for t in towns.values()), "mit Hauspreis")


if __name__ == "__main__":
    main()
