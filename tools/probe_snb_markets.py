#!/usr/bin/env python3
"""Probe: SNB data portal cubes for Swiss equity index and Confederation bond yields (for /rendite.html comparison).
Prints dimensions and yearly year-end values. Read-only, run via the probe workflow."""
import csv, io, json, urllib.request
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120) as r:
        return r.read().decode("utf-8-sig")
def walk(items, path=()):
    for it in items:
        yield it, path
        yield from walk(it.get("dimensionItems", []), path + (it["name"],))
import sys
CUBES = sys.argv[1:] or ["capchstocki", "rendoblim", "zimoma"]
for cube in CUBES + ["snbbipo", "bakredinlam", "hypoforch"]:
    print("=====", cube)
    try:
        dims = json.loads(get(f"https://data.snb.ch/api/cube/{cube}/dimensions/en"))["dimensions"]
        for d in dims:
            for it, path in walk(d.get("dimensionItems", [])):
                if not it.get("dimensionItems"):
                    print("  dim", d["id"], it["id"], "/".join(path + (it["name"],)))
        rows = list(csv.reader(io.StringIO(get(f"https://data.snb.ch/api/cube/{cube}/data/csv/en")), delimiter=";"))
        h = next(i for i, r in enumerate(rows) if r and r[0] == "Date")
        print("  header", rows[h])
        ser = {}
        for r in rows[h + 1:]:
            if len(r) >= 3 and r[-1]:
                ser.setdefault(tuple(r[1:-1]), {})[r[0]] = r[-1]
        for k, v in ser.items():
            ye = {d[:4]: x for d, x in sorted(v.items()) if d[5:7] in ("12", "") or len(d) == 4}
            print("  series", k, "n", len(v), "first", min(v), "last", max(v), json.dumps({y: ye[y] for y in sorted(ye) if y >= "1995"}))
            print("  recent", k, json.dumps({d: x for d, x in sorted(v.items())[-30:]}))
    except Exception as e:
        print("  failed", repr(e)[:200])
