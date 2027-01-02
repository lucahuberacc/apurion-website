#!/usr/bin/env python3
"""Residents per municipality for the town pages (index.html, card «Wer hier wohnt»). Output: data/residents.json

Source: BFS, STATPOP, cube px-x-0102010000_101 (permanent resident population on 31 December by municipality, citizenship Swiss/foreign, age),
terms of use OPEN-BY (free use including commercial, source required). New edition every August: run this script by hand, then tools/check_data.py.
Only municipalities on the site (data/demo.json, data/demo_ag.json). Per municipality:
  p  residents, newest year      g  change of p over ten years in percent
  i  median taxable income of the taxpayers (ESTV, direct federal tax, normal cases; interpolated from income classes in build_features_ch.py, so an estimate),
     z = year of a later merger that i does not cover yet
  x  municipalities that are added here because they merged later than the cube's territorial status
  a  [0–19, 20–64, 65+] in percent      k  change of the number of 0–19 year olds over ten years in percent      f  foreign citizens in percent
Privacy and meaning (Luca 2.1.2027: only show what is okay to be shown): shares only, no head counts of groups and no single nationalities.
A share whose group, or the rest of it, has fewer than MIN people is left out, and so is k when either year has fewer than KMIN children (a few families would move it a lot).
Merged municipalities: the cube carries its own territorial status through all years. Municipalities merged into ours after that status are added (data/steuer_ag.json, «zu»).

Usage: python3 build_residents.py [local .px file]"""
import json
import re
import sys
import tempfile
import urllib.request

ORDER, API = "px-x-0102010000_101", "https://dam-api.bfs.admin.ch/hub/api/dam/assets"
MIN, KMIN, SPAN = 20, 50, 10
ALL = "-99999"
INC_YEAR = 2023                                    # tax year of incMed in data/features_ch.json


def fetch():
    req = urllib.request.Request(f"{API}?orderNr={ORDER}&limit=5&language=de", headers={"accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        x = next(a for a in json.load(r)["data"] if a["bfs"]["lifecycle"]["code"] == "CURRENT")
    if not any(t["code"] == "OPEN-BY" for t in x["description"]["categorization"]["termsOfUse"]):
        raise SystemExit("terms of use are no longer OPEN-BY: check before publishing")
    size = next(k["size"] for k in x["links"] if k.get("size"))
    for _ in range(4):                             # the server sometimes closes the connection early, without an error
        f = tempfile.NamedTemporaryFile(suffix=".px")
        try:
            with urllib.request.urlopen(f"{API}/{x['ids']['damId']}/master", timeout=60) as r:
                while b := r.read(1 << 20):
                    f.write(b)
        except OSError as e:
            print("download:", e)
        f.flush()
        if f.tell() == size:
            return f
    raise SystemExit("download incomplete")


def read(path):
    """-> years, {code: name}, {(year, code, citizenship): [total, age 0, age 1, …]} for the permanent resident population, both sexes"""
    with open(path, encoding="utf-8-sig") as fh:
        head = []
        for line in fh:
            if line.startswith("DATA="):
                break
            head.append(line)
        h = "".join(head)
        val = lambda kind, name: re.findall(r'"([^"]*)"', re.search(rf'^{kind}\("{re.escape(name)}"\)=(.*?);\s*$', h, re.M | re.S).group(1))
        stub = re.findall(r'"([^"]*)"', re.search(r"^STUB=(.*?);\s*$", h, re.M | re.S).group(1))
        if [s.split(" ")[0] for s in stub] != ["Jahr", "Kanton", "Bevölkerungstyp", "Staatsangehörigkeit", "Geschlecht"] or re.search(r'^HEADING="Alter";', h, re.M) is None:
            raise SystemExit(f"cube layout changed: {stub}")
        C = [val("CODES", s) for s in stub]
        if val("CODES", "Alter") != [ALL] + [str(i) for i in range(101)]:
            raise SystemExit("age classes changed")
        status = re.search(r"Gemeinden / (\d\d)\.(\d\d)\.(\d{4})", h)
        names = {c: re.sub(r"^\.+\d+ ", "", n) for c, n in zip(C[1], val("VALUES", stub[1])) if n.startswith("......")}
        out, n = {}, 0
        for y in C[0]:
            for g in C[1]:
                for t in C[2]:
                    for z in C[3]:
                        for s in C[4]:
                            line = fh.readline()
                            n += 1
                            if t == "1" and s == ALL and g in names:
                                v = line.replace(";", " ").split()
                                if len(v) != 102:
                                    raise SystemExit(f"row {n}: {len(v)} values")
                                if not all(x.isdigit() for x in v) or sum(map(int, v[1:])) != int(v[0]):
                                    raise SystemExit(f"row {n} ({y}, {names[g]}): missing value, or ages do not add up to the total")
                                out[int(y), int(g), z] = [int(x) for x in v]
        if fh.read().strip(" \r\n;"):
            raise SystemExit("more rows than expected")
    return [int(y) for y in C[0]], {int(c): n for c, n in names.items()}, out, "-".join(reversed(status.groups()))


def facts(now, old, foreign):
    """now, old, foreign: [total, age 0, …]"""
    band = lambda r: (sum(r[1:21]), sum(r[21:66]), sum(r[66:]))
    p, a, k0 = now[0], band(now), band(old)[0]
    if sum(a) != p or not p:
        raise SystemExit("ages do not add up to the total")
    o = {"p": p}
    if old[0]:
        o["g"] = round(100 * (p / old[0] - 1), 2)
    if min(a) >= MIN:
        o["a"] = [round(100 * x / p, 2) for x in a]
    if min(a[0], k0) >= KMIN:
        o["k"] = round(100 * (a[0] / k0 - 1), 2)
    if min(foreign[0], p - foreign[0]) >= MIN:
        o["f"] = round(100 * foreign[0] / p, 2)
    return o


def main():
    f = None if len(sys.argv) > 1 else fetch()
    years, names, D, status = read(sys.argv[1] if len(sys.argv) > 1 else f.name)
    y1, y0 = years[-1], years[-1] - SPAN
    code = {n: c for c, n in names.items()}
    zu = json.load(open("data/steuer_ag.json"))["zu"]
    inc = json.load(open("data/features_ch.json"))["byBfs"]
    by = {}
    for site in ("demo", "demo_ag"):
        for b in json.load(open(f"data/{site}.json"))["m"]:
            parts = [int(b)] + [code[n] for _, n in zu.get(b, []) if n in code and D[y1, code[n], ALL][0]]
            if len(parts) > 1:
                extra = ", ".join(names[c] for c in parts[1:])
                print("merged after", status, b, [names[c] for c in parts])
            row = lambda y, z: [sum(x) for x in zip(*(D[y, c, z] for c in parts))]
            by[b] = facts(row(y1, ALL), row(y0, ALL), row(y1, "2"))
            if len(parts) > 1:
                by[b]["x"] = extra
            if (inc.get(b) or {}).get("incMed"):
                by[b]["i"] = inc[b]["incMed"]
                if late := [y for y, _ in zu.get(b, []) if y > INC_YEAR]:
                    by[b]["z"] = max(late)
    meta = {"year": y1, "from": y0, "incYear": INC_YEAR, "status": status, "cube": ORDER, "url": f"https://www.pxweb.bfs.admin.ch/pxweb/de/{ORDER}/{ORDER}/{ORDER}.px"}
    with open("data/residents.json", "w", encoding="utf-8") as fh:
        json.dump({"meta": meta, "byBfs": by}, fh, separators=(",", ":"))
    print(len(by), "municipalities,", y0, "to", y1, "| without", {k: [b for b, o in by.items() if k not in o] for k in "gakfi"})


if __name__ == "__main__":
    main()
