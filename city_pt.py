#!/usr/bin/env python3
"""Public transport to three more cities near the canton borders: Olten, Schaffhausen and Rapperswil. Only candidates for the
nearby city (field nc in build_demo.py and build_demo_ag.py), not destinations of the search.
Same rule as work_pt.py and ag_work_pt.py: same departure stop per municipality (data/zh.json, data/ag_work_pt.json), fastest trip
leaving 07:00-07:59, number of distinct departures in that hour. Same days as the stored values of the other cities of
the same canton, so that the cities stay comparable: Zurich municipalities use meta.dates of data/work_pt.json (refreshed every month
by update-data), Aargau municipalities meta.dates of data/ag_work_pt.json (refreshed by hand after the timetable change). Only municipalities within MAX_KM (straight line) are asked.
Restartable: answers from one of those days are kept; a query without an answer keeps the previous value with its old day.
-> data/city_pt.json {"meta": {...}, "t": {dest: {bfs: {"min", "tr", "ph", "day"}}}}"""
import json, os, time

from commute_all import km
from work_pt import ask

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "data", "city_pt.json")
# key: (station id, name, lat, lon)
DEST = {"olt": ("8500218", "Olten", 47.3519, 7.9077), "sha": ("8503424", "Schaffhausen", 47.6983, 8.6327),
        "rap": ("8503110", "Rapperswil SG", 47.2249, 8.8168)}
MAX_KM = 30
TIME_BUDGET = int(os.environ.get("TIME_BUDGET", "720"))         # seconds; tools/probe_city_pt.py runs in a 15-minute job


def candidates(path=PATH):
    """{dest: {bfs: {...}}} for the build scripts; empty without the file. Without a departure in the hour a city does not count."""
    try:
        t = json.load(open(path))["t"]
    except (FileNotFoundError, ValueError, KeyError):
        t = {}
    return {k: {b: x for b, x in (t.get(k) or {}).items() if x.get("min") and x.get("ph")} for k in DEST}


def days_of(d):
    """Query days of a travel-time file: meta.dates, or the single meta.date of older files."""
    m = d["meta"]
    return list(m.get("dates") or [m["date"]])


def main():
    load = lambda f: json.load(open(os.path.join(HERE, "data", f)))
    stops = {b: v["sid"] for b, v in load("zh.json")["transit"].items() if v.get("sid") and b != "261"}
    zh_stops, zh_days = set(stops), days_of(load("work_pt.json"))
    days = {b: zh_days for b in stops}
    ag = load("ag_work_pt.json")
    stops.update({b: s[0] for b, s in ag["s"].items()})
    days.update({b: days_of(ag) for b in ag["s"]})
    feats = load("features_ch.json")["byBfs"]
    try:
        old = json.load(open(PATH))["t"]
    except (FileNotFoundError, ValueError, KeyError):
        old = {}
    out, miss, t0 = {k: dict(old.get(k) or {}) for k in DEST}, {k: [] for k in DEST}, time.monotonic()
    for k, (sid, _, la, lo) in DEST.items():
        for b in sorted(stops, key=int):
            v = feats.get(b) or {}
            if v.get("lat") is None or km((v["lat"], v["lon"]), (la, lo)) > MAX_KM or (out[k].get(b) or {}).get("day") in days[b]:
                continue
            x = ask(stops[b], sid, days[b]) if time.monotonic() - t0 < TIME_BUDGET else None
            if x:
                out[k][b] = x
            else:
                miss[k].append(b)
        print(DEST[k][1], len(out[k]), "no answer (previous value kept):", miss[k] or "none", flush=True)
    # Values kept from other days (no answer now or earlier) count as stale: a workflow warning, not only the log (Katelyn 01.01.2027)
    for k in DEST:
        for kt, bs in (("ZH", zh_stops), ("AG", set(ag["s"]))):
            n = sum(1 for b, x in out[k].items() if b in bs and x.get("day") not in days[b])
            if n:
                print(f"::warning::city_pt {DEST[k][1]} {kt}: {n} values from another day kept (no answer)", flush=True)
    meta = {"date": zh_days[0], "dates": {"ZH": zh_days, "AG": days_of(ag)}, "window": "07:00-08:00", "maxKm": MAX_KM, "source": "transport.opendata.ch", "dest": {k: v[1] for k, v in DEST.items()}}
    with open(PATH + ".tmp", "w") as fh:
        json.dump({"meta": meta, "t": out}, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(PATH + ".tmp", PATH)


if __name__ == "__main__":
    main()
