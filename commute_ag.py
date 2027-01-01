#!/usr/bin/env python3
"""Travel times from every Aargau municipality to a destination the user types in (Luca 1.1.2027: «Bünzen» found nothing).
Called at the end of commute_all.py with what is left of that night's budget, so the open Zurich destinations always come first;
data/commute/*.json (Zurich origins) is only read here, never written.

Destinations: the ones of data/commute/index.json plus every Aargau municipality, without the fixed places (FIXED: the page has
their times in data/demo_ag.json). Stops: data/commute/index.json, otherwise data/ag_work_pt.json. Same query as commute_all.py.
Car: OSRM table as in commute_all.py, but only pairs without a stored time (free-flow times do not change from night to night).
Transit: only origins within CAR_MAX minutes by car. Farther ones stay without a transit time and do not count as missing.
Order: FIRST, then the Aargau municipalities by number of dwellings, then the others, nearest to an Aargau municipality first.

-> data/commute/ag/index.json and data/commute/ag/<bfs>.json, same format as data/commute; in the index also
   "z": 1 if the destination has times from the Zurich municipalities too, "co": 1 if it is car only (fewer than MIN_PT origins in range)."""
import json, os, time, urllib.parse
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ZH = os.path.join(HERE, "data", "commute")
OUT = os.path.join(ZH, "ag")
FIXED = {"261", "230", "1711", "4021", "4001"}      # Zürich HB, Winterthur, Zug, Baden, Aarau
FIRST = ["4229"]                                    # Bünzen: the place Luca typed
# Known transit trips that start farther away by car (Aargau to the fixed places and Bünzen): up to 75 minutes 2 of 1025, up to 90 minutes
# 20 of 1259; with a limit of 50 it would be 74 and 193. Raising it later takes "f" away from finished destinations (car only until asked again).
CAR_MAX = 60
MIN_PT = 10


def jload(*p):
    with open(os.path.join(HERE, "data", *p), encoding="utf-8") as f:
        return json.load(f)


def dump(obj, path):
    """Whole file or nothing: a job killed while writing leaves the old file."""
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def places(zh_index, coords):
    """-> origins {bfs: (sid, (lat, lon))}, destinations {bfs: {n, k, s, sid, c, z}}; coords: points of places outside the four cantons"""
    feat, stops, ag = jload("features_ch.json")["byBfs"], jload("ag_work_pt.json")["s"], jload("demo_ag.json")["m"]
    pt = lambda b: (feat[b]["lat"], feat[b]["lon"]) if feat.get(b, {}).get("lat") is not None else coords.get(b)
    orig = {b: (stops.get(b, (None,))[0], pt(b)) for b in ag if pt(b)}        # without a stop: car only
    dest = {}
    for b, e in zh_index.items():
        if b not in FIXED:
            sid, s = (e["sid"], e["s"]) if e.get("sid") else stops.get(b, (None, None))
            dest[b] = {"n": e["n"], "k": e["k"], "s": s, "sid": sid, "c": pt(b), "z": 1}
    for b, m in ag.items():
        if b not in FIXED and b not in dest:
            sid, s = stops.get(b, (None, None))
            dest[b] = {"n": m["n"], "k": "ag", "s": s, "sid": sid, "c": pt(b)}
    return orig, dest


def transit(ca, sid_from, sid_to, day):
    """Fastest trip leaving 07:00-07:59 as in commute_all.py: minutes, None without a trip; raises LookupError without an answer."""
    r = ca.jget(ca.TRANSPORT + "connections?" + urllib.parse.urlencode(
        {"from": sid_from, "to": sid_to, "date": day.isoformat(), "time": "07:00", "limit": 16}))
    if r is None:
        raise LookupError
    cons = [(ca.minutes(c["duration"]), dep) for c in r.get("connections") or []
            for dep in [((c.get("from") or {}).get("departure") or "")[11:16]] if c.get("duration") and dep]
    peak = [c for c in cons if "07:00" <= c[1] < "08:00"]
    return min(peak or cons)[0] if cons else None


def run(ca, coords, limit, seconds, out=OUT, today=None):
    """ca: the running commute_all module (no second import: it holds the start time and the exception classes).
    limit: transit queries left, seconds: budget since ca.T0. Returns the number of queries used."""
    today = today or date.today()
    os.makedirs(out, exist_ok=True)
    orig, dest = places(jload("commute", "index.json")["d"], coords)
    old = {b: ca.load(os.path.join(out, b + ".json"), {}) for b in dest}
    oidx = ca.load(os.path.join(out, "index.json"), {"d": {}}).get("d", {})
    pt = {b: {o: v[0] for o, v in (old[b].get("t") or {}).items() if v[0] is not None} for b in dest}
    car = {b: {o: v[1] for o, v in (old[b].get("t") or {}).items() if v[1] is not None} for b in dest}
    miss = {b: set(old[b].get("x") or []) for b in dest}
    pdate = {b: old[b].get("pd") for b in dest}
    for b, e in dest.items():
        if oidx.get(b, {}).get("sid") not in (None, e["sid"]):      # another stop: its stored transit times are void
            pt[b], miss[b], pdate[b] = {}, set(), None

    need = {b: e["c"] for b, e in dest.items() if e["c"] and any(o not in car[b] for o in orig)}
    if need:
        new = ca.car_matrix({o: v[1] for o, v in orig.items() if any(o not in car[b] for b in need)}, need)
        for b in need:
            for o, v in new[b].items():
                car[b].setdefault(o, v)
    for b in dest:
        if b in orig:
            car[b][b] = 0

    reach = {b: [o for o in sorted(orig, key=int) if orig[o][0] and car[b].get(o, 999) <= CAR_MAX] for b in dest}
    co = {b for b in dest if not dest[b]["sid"] or len(car[b]) == len(orig) and len(reach[b]) < MIN_PT}
    todo = lambda b: [] if b in co else [o for o in reach[b] if o not in pt[b] and o not in miss[b]]
    feat = jload("features_ch.json")["byBfs"]
    size = lambda b: feat.get(b, {}).get("dwellings") or 0
    order = sorted(dest, key=lambda b: (b not in FIRST, dest[b]["k"] != "ag", -size(b) if dest[b]["k"] == "ag" else min(car[b].values(), default=999), int(b)))
    change, day = ca.timetable_change(today).isoformat(), ca.query_day(today)
    due = sorted((b for b in dest if b not in co and pdate[b] and (pdate[b] < change or ca.festive(pdate[b]))),
                 key=lambda b: (pdate[b], order.index(b)))
    used, fails, stop = 0, 0, None
    try:
        for b in ca.make_queue(order, due, todo):
            first = b in due
            for o in (reach[b] if first else todo(b)):
                if used >= limit or time.monotonic() - ca.T0 >= seconds:
                    stop = "budget"
                    raise StopIteration
                if first:                       # due: emptied only when its turn has come
                    pt[b], miss[b], pdate[b], first = {}, set(), day.isoformat(), False
                if o == b:
                    pt[b][o] = 0
                    continue
                used += 1
                try:
                    v = transit(ca, orig[o][0], dest[b]["sid"], day)
                except LookupError:
                    fails += 1
                    if fails >= 20:
                        stop = "20 failed requests in a row"
                        raise StopIteration
                    continue
                fails = 0
                if v is None:
                    miss[b].add(o)
                else:
                    pt[b][o] = v
                pdate[b] = day.isoformat()
                time.sleep(0.3)
    except StopIteration:
        pass
    except ca.RateLimited:
        stop = "rate limit (HTTP 429)"

    index = {}
    for b, e in dest.items():
        if not car[b]:                          # no car time yet (routing did not answer): leave the place out, next run adds it
            continue
        t = {o: [pt[b].get(o), car[b].get(o)] for o in sorted(set(pt[b]) | set(car[b]), key=int)}
        if b in t:
            t[b] = [0, 0]
        f = {"pd": pdate[b], "t": t, "x": sorted(miss[b], key=int)}
        if f != old[b]:
            dump(f, os.path.join(out, b + ".json"))
        i = index[b] = {"n": e["n"], "k": e["k"], "s": e["s"], "sid": e["sid"],
                        "p": sum(v[0] is not None for v in t.values()), "c": sum(v[1] is not None for v in t.values())}
        if e.get("z"):
            i["z"] = 1
        if b in co:
            i["co"] = 1
        elif not todo(b) and len(car[b]) == len(orig):      # complete only with every car time, the page falls back to the car
            i["f"] = 1
    left = sum(len(todo(b)) for b in index)
    meta = {"updated": today.isoformat(), "window": "07:00-08:00 (Tuesday)", "carMax": CAR_MAX, "origins": len(orig),
            "destinations": len(index), "transitComplete": sum("f" in i for i in index.values()),
            "source": "transport.opendata.ch (timetable), routing.openstreetmap.de (OSRM, OpenStreetMap), swisstopo swissBOUNDARIES3D"}
    dump({"meta": meta, "d": index}, os.path.join(out, "index.json"))
    print(f"Aargau origins: {len(orig)}, destinations {len(index)}, car only {len(co)}, transit complete {meta['transitComplete']}; "
          f"queries this run: {used}, still open: {left}" + (f"; stopped: {stop}" if stop else ""))
    return used
