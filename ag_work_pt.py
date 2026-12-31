#!/usr/bin/env python3
"""Public transport from every Aargau municipality to the places people commute to: Zürich HB, Aarau, Baden, Basel, Zug,
Luzern, Winterthur and Zürich Flughafen. Same rule as for Zurich (work_pt.py): fastest trip leaving 07:00-07:59 on a Tuesday outside the
holidays, number of distinct departures in that hour, the faster of two Tuesdays.

Departure stop: a station inside the municipality, train station first (station_in in commute_all.py), kept once stored.
Destinations further than MAX_CAR minutes by car (data/car_times.json, data/features_ch.json) are not asked, except Zürich HB.
Restartable: answers of the same query days are kept; a query without an answer keeps the previous value with its old day.
-> data/ag_work_pt.json {"meta": {...}, "s": {bfs: [stop id, stop name]}, "t": {dest: {bfs: {"min", "tr", "ph", "day"}}}}"""
import json, math, os, sys
from datetime import date

from commute_all import SearchFailed, km, station_in, transit_days
from work_pt import ask

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "data", "ag_work_pt.json")
# key: (station id, name, BFS number inside the canton, lat, lon)
DEST = {"hb": ("8503000", "Zürich HB", None, 47.3779, 8.5403), "aar": ("8502113", "Aarau", "4001", 47.3913, 8.0513),
        "bad": ("8503504", "Baden", "4021", 47.4764, 8.3077), "bas": ("8500010", "Basel SBB", None, 47.5474, 7.5896),
        "zug": ("8502204", "Zug", None, 47.1736, 8.5150), "luz": ("8505000", "Luzern", None, 47.0502, 8.3102),
        "win": ("8506000", "Winterthur", None, 47.5003, 8.7237), "apt": ("8503016", "Zürich Flughafen", None, 47.4504, 8.5624)}
MAX_KM = {"hb": 999, "aar": 40, "bad": 40, "bas": 60, "zug": 45, "luz": 50, "win": 50, "apt": 50}   # straight line


def main():
    feats = json.load(open(os.path.join(HERE, "data", "features_ch.json")))["byBfs"]
    ag = json.load(open(os.path.join(HERE, "data", "ag.json")))
    geo = {f["id"]: f for f in ag["geo"]["features"]}
    try:
        old = json.load(open(PATH))
    except (FileNotFoundError, ValueError):
        old = {"s": {}, "t": {}}
    days = [d.isoformat() for d in transit_days(date.today())]
    if os.environ.get("ONE_DAY"):
        days = days[:1]
    stops, out = dict(old["s"]), {k: dict((old["t"].get(k) or {})) for k in DEST}
    meta = {"date": days[0], "dates": days, "window": "07:00-08:00", "dest": {k: v[1] for k, v in DEST.items()}}

    def save():
        with open(PATH + ".tmp", "w") as fh:
            json.dump({"meta": meta, "s": stops, "t": out}, fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(PATH + ".tmp", PATH)

    for b in sorted(geo, key=int):
        if b in stops:
            continue
        v = feats[b]
        try:
            sid, name = station_in(v.get("name") or geo[b]["properties"]["name"], geo[b]["geometry"], centre=(v["lat"], v["lon"]))
        except SearchFailed:
            continue
        if sid:
            stops[b] = [sid, name]
    save()
    print("stops:", len(stops), "missing:", sorted(set(geo) - set(stops)), flush=True)
    miss = {k: [] for k in DEST}
    for i, b in enumerate(sorted(stops, key=int)):
        v = feats[b]
        for k, (sid, _, home, la, lo) in DEST.items():
            if km((v["lat"], v["lon"]), (la, lo)) > MAX_KM[k]:
                out[k].pop(b, None); continue
            if b == home:
                out[k][b] = {"min": 0, "tr": 0}; continue
            if (out[k].get(b) or {}).get("day") in days:
                continue
            x = ask(stops[b][0], sid, days)
            if x:
                out[k][b] = x
            else:
                miss[k].append(b)
        if i % 10 == 9:
            save(); print(i + 1, flush=True)
    save()
    print({k: len(v) for k, v in out.items()}, "no answer:", {k: v for k, v in miss.items() if v})
    if len(out["hb"]) < 180:
        sys.exit("too few results for Zürich HB")


if __name__ == "__main__":
    main()
