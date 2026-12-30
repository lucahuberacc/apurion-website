#!/usr/bin/env python3
"""Public transport from every Zurich municipality to the other big work places: Winterthur, Zürich Flughafen,
Zug and Baden, with connections per hour ("ph": distinct departures 07:00-07:59, counted like perHour in update-data.py). Same method as the trip to Zürich HB in update-data.py: same departure stop per municipality
(data/zh.json transit.sid), same days (transit_days in commute_all.py) and same rule: the faster of two Tuesdays, leaving 07:00-07:59, with transfers and
departures of that day. Without an answer the previous value stays with its old day.
The municipality that contains the destination gets 0 minutes ("on site"), like the city of Zurich for Zürich HB.
-> data/work_pt.json {"meta": {...}, "t": {dest: {bfs: {"min": m, "tr": transfers, "ph": n, "day": day of the values}}}}"""
import json, os, time, urllib.parse, urllib.request
from datetime import date

from commute_all import transit_days

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
API = "https://transport.opendata.ch/v1/connections"
# key: (station id, station name, BFS number of the municipality that contains it, or None outside the canton)
DEST = {"win": ("8506000", "Winterthur", "230"), "apt": ("8503016", "Zürich Flughafen", "62"),
        "zug": ("8502204", "Zug", None), "bad": ("8503504", "Baden", None)}
HB_SID = "8503000"            # origin for the city of Zurich itself


def jget(u, tries=4):
    err = None
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:
            err = e
            time.sleep(4 * (a + 1))
    print("  failed:", repr(err)[:100])
    return None


def minutes(dur):             # "00d00:31:00" -> 31
    d, hms = dur.split("d")
    h, m, _ = hms.split(":")
    return int(d) * 1440 + int(h) * 60 + int(m)


def ask(origin, dest, days):
    """Fastest trip of the given days, same rule as load_transit in update-data.py; None if no day gives an answer."""
    runs = []
    for day in days:
        r = jget(API + "?" + urllib.parse.urlencode({"from": origin, "to": dest, "date": day, "time": "07:00", "limit": 16}))
        cons = []
        for c in (r or {}).get("connections") or []:
            dep = ((c.get("from") or {}).get("departure") or "")[11:16]
            if c.get("duration") and dep:
                cons.append((minutes(c["duration"]), c.get("transfers") or 0, dep))
        peak = [c for c in cons if "07:00" <= c[2] < "08:00"]
        if cons:
            m, tr, _ = min(peak or cons)
            runs.append((m, tr, len({c[2] for c in peak}), day))
        time.sleep(0.25)
    if not runs:
        return None
    m, tr, ph, day = min(runs, key=lambda r: r[:2])
    return {"min": m, "tr": tr, "ph": ph, "day": day}


def main():
    zh = json.load(open(os.path.join(HERE, "data", "zh.json")))
    origins = {b: v["sid"] for b, v in zh["transit"].items() if v.get("sid")}
    origins["261"] = HB_SID
    path = os.path.join(HERE, "data", "work_pt.json")
    try:
        old = json.load(open(path))
    except (FileNotFoundError, ValueError):
        old = {"meta": {}, "t": {}}
    days = [d.isoformat() for d in transit_days(date.today())]     # same days as update-data.py
    out = {k: {} for k in DEST}
    for key, (sid, name, home) in DEST.items():
        miss = []
        for b in sorted(origins, key=int):
            if b == home:
                out[key][b] = {"min": 0, "tr": 0}
                continue
            x = ask(origins[b], sid, days)
            if x is None:                                          # keep the previous value with its old day
                miss.append(b)
                x = (old["t"].get(key) or {}).get(b)
                if x:
                    x = {"day": old["meta"].get("date"), **x}
            if x:
                out[key][b] = x
        print(f"{name}: {len(out[key])} municipalities, no answer (previous value kept): {miss or 'none'}; Adliswil {out[key].get('131')}, Zürich {out[key].get('261')}")
        if len(out[key]) - len(miss) < 140:
            raise SystemExit(f"too few results for {name}")
    meta = {"date": days[0], "dates": days, "window": "07:00-08:00", "dest": {k: v[1] for k, v in DEST.items()}}
    json.dump({"meta": meta, "t": out}, open(path, "w"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
