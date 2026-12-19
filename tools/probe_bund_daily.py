#!/usr/bin/env python3
"""Probe: daily yield of 10-year Confederation bonds on the SNB data portal (candidate cubes), plus the monthly
mortgage cube zikrepro and monthly bond yields rendoblim to measure the usual spread. Read-only, probe workflow."""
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
for cube in (sys.argv[1:] or ["rendeidglfzch", "rendeidgeurch", "rendeidgdtch", "rendeidglfzchm", "rendeidgeurchm"]):
    print("=====", cube)
    try:
        dims = json.loads(get(f"https://data.snb.ch/api/cube/{cube}/dimensions/en"))["dimensions"]
        for d in dims:
            for it, path in walk(d.get("dimensionItems", [])):
                if not it.get("dimensionItems"):
                    print("  dim", d["id"], it["id"], "/".join(path + (it["name"],)))
        rows = list(csv.reader(io.StringIO(get(f"https://data.snb.ch/api/cube/{cube}/data/csv/en")), delimiter=";"))
        h = next(i for i, r in enumerate(rows) if r and r[0] == "Date")
        ser = {}
        for r in rows[h + 1:]:
            if len(r) >= 3 and r[-1]:
                ser.setdefault(tuple(r[1:-1]), {})[r[0]] = r[-1]
        for k, v in ser.items():
            print("  series", k, "n", len(v), "first", min(v), "last", max(v), "recent", json.dumps(dict(sorted(v.items())[-8:])))
    except Exception as e:
        print("  failed", repr(e)[:200])
