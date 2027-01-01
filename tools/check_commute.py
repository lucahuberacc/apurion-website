#!/usr/bin/env python3
"""Check data/commute (written nightly by commute_all.py) before it is committed.

Claude Luca 26.12.2026: tools/check_data.py only looks at the top level of data/, so a broken or
cut-off file from the nightly run would land on main unnoticed. This check reports such errors (exit code 1);
in commute-all.yaml it only warns (continue-on-error) and does not stop the commit (Luca's decision 42 open;
Claude Luca 26.12.2026 08:54: for data/commute a report is enough, the next nightly run rewrites broken files).

Checks:
  - every *.json in data/commute loads
  - index.json has "meta" and "d"; every entry in "d" is an object with a non-empty name "n" and canton "k" (the page's
    cFind() reads e.n for every entry and dBtn()/dName() call e.k.toUpperCase() for every hit, so one null entry or a
    missing name or canton breaks the destination search; "k" added after Claude Luca 26.12.2026 09:51), has its <bfs>.json and every
    <bfs>.json has an entry
  - <bfs>.json: "pd" is null or YYYY-MM-DD, "t" maps origin numbers to [transit, car] with whole minutes >= 0 or null,
    "x" (optional) is a list of origin numbers
  - index "p"/"c" equal the number of transit/car times in the file

The subfolder "ag" (times from the Aargau municipalities, commute_ag.py, 1.1.2027) has the same format and the same checks; also
every entry has a car time from every origin (index "c" = meta.origins), because the page falls back to the car.

Usage: python tools/check_commute.py [folder]   (default data/commute); exit code 1 on errors.
"""
import json
import os
import re
import sys

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_MIN = 24 * 60


def minutes_ok(v):
    return v is None or (isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= MAX_MIN)


def check(base):
    errs = []

    def err(f, path, msg):
        errs.append(f"{f} {path}: {msg}")

    files = {}
    for name in sorted(os.listdir(base)):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(base, name), encoding="utf-8") as fh:
                files[name] = json.load(fh)
        except Exception as e:  # noqa: BLE001
            err(name, "$", f"kein gültiges JSON ({e})")

    idx = files.pop("index.json", None)
    if idx is None:
        if "index.json" not in [e.split(" ")[0] for e in errs]:
            err("index.json", "$", "Datei fehlt")
        return errs
    if not isinstance(idx, dict) or not isinstance(idx.get("meta"), dict) or not isinstance(idx.get("d"), dict):
        err("index.json", "$", "erwartet {meta: {...}, d: {...}}")
        return errs
    d = idx["d"]

    for b, e in d.items():
        if not isinstance(e, dict):
            err("index.json", f"$.d.{b}", f"kein Objekt: {str(e)[:40]!r}")
        else:
            if not (isinstance(e.get("n"), str) and e["n"].strip()):
                err("index.json", f"$.d.{b}.n", "Name fehlt oder leer")
            if not (isinstance(e.get("k"), str) and e["k"].strip()):
                err("index.json", f"$.d.{b}.k", "Kanton fehlt oder leer")
        if b + ".json" not in files and not any(e.startswith(b + ".json ") for e in errs):
            err("index.json", f"$.d.{b}", "Datei fehlt")
    for name, f in files.items():
        b = name[:-5]
        if b not in d:
            err(name, "$", "kein Eintrag in index.json")
        if not isinstance(f, dict):
            err(name, "$", "kein Objekt")
            continue
        pd = f.get("pd")
        if not (pd is None or (isinstance(pd, str) and DATE.match(pd))):
            err(name, "$.pd", f"kein Datum: {str(pd)[:40]!r}")
        t = f.get("t")
        if not isinstance(t, dict):
            err(name, "$.t", "fehlt oder kein Objekt")
            continue
        np = nc = 0
        for o, v in t.items():
            if not o.isdigit():
                err(name, f"$.t.{o}", "Schlüssel keine BFS-Nummer")
            if not (isinstance(v, list) and len(v) == 2 and minutes_ok(v[0]) and minutes_ok(v[1])):
                err(name, f"$.t.{o}", f"erwartet [Minuten|null, Minuten|null]: {str(v)[:40]!r}")
                continue
            np += v[0] is not None
            nc += v[1] is not None
        x = f.get("x", [])
        if not (isinstance(x, list) and all(isinstance(o, str) and o.isdigit() for o in x)):
            err(name, "$.x", "erwartet Liste von BFS-Nummern")
        e = d.get(b)
        if isinstance(e, dict):
            if e.get("p") != np:
                err("index.json", f"$.d.{b}.p", f"{e.get('p')!r} ≠ {np} ÖV-Zeiten in {name}")
            if e.get("c") != nc:
                err("index.json", f"$.d.{b}.c", f"{e.get('c')!r} ≠ {nc} Auto-Zeiten in {name}")
    return errs


def check_ag(base):
    """Errors of base/ag, [] if the folder does not exist."""
    ag = os.path.join(base, "ag")
    if not os.path.isdir(ag):
        return []
    errs = check(ag)
    try:
        with open(os.path.join(ag, "index.json"), encoding="utf-8") as fh:
            idx = json.load(fh)
        n = idx["meta"]["origins"]
        for b, e in idx["d"].items():
            if e.get("c") != n:
                errs.append(f"index.json $.d.{b}.c: {e.get('c')!r} statt {n} Auto-Zeiten")
    except Exception as e:  # noqa: BLE001
        errs.append(f"index.json $: nicht prüfbar ({e!r})")
    return ["ag/" + e for e in errs]


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else os.path.join("data", "commute")
    errs = check(base) + check_ag(base)
    if errs:
        print(f"check_commute: {len(errs)} Fehler")
        for e in errs[:200]:
            print("  " + e)
        return 1
    n = sum(1 for _, _, fs in os.walk(base) for x in fs if x.endswith(".json"))
    print(f"check_commute: ok ({n} Dateien)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
