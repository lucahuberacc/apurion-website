#!/usr/bin/env python3
"""Travel times for a commute destination the user types in (Luca 22.12.2026): from every Zurich municipality to every
municipality in the Canton of Zurich and to every municipality whose centre lies within 30 km of Zürich HB.

Transit: same method as work_pt.py and update-data.py: one fixed stop per origin municipality (data/zh.json transit.sid,
Zürich HB for the city of Zurich), fastest trip leaving 07:00-07:59 on a Tuesday outside 20.12.-06.01. (transport.opendata.ch). Destination stop:
for Zurich municipalities the same fixed stop, outside the canton a station inside the municipality (train first).
Car: OSRM table (routing.openstreetmap.de), no traffic, between the dwelling-weighted points of data/features_ch.json
(outside the four cantons there: centre of the municipality area).

About 290 destinations x 159 origins are ~46,000 timetable queries (first run 22.12.2026: 290 destinations, 43,515 left). Each run therefore does at most MAX_REQ (default 3000)
and stops transit queries after TIME_BUDGET seconds (default 3000 = 50 min; the workflow sets 6000 = 100 min, within the 120-minute job limit; Claude Luca 27.12.2026: 1.92 s per query, 1740 instead of 3000 queries in 60 min), and keeps what earlier runs found; destinations nearest to Zürich HB come first. Car times are recomputed in full each run.
After the yearly timetable change (Sunday after the second Saturday in December), every destination whose timetable date
lies before the change is recomputed, oldest first, as many per run as the budgets allow, after incomplete destinations
(only destinations with a stop count, and not in a run limited by HTTP 429, a failing station search or the time budget).

-> data/commute/index.json  {"meta": {...}, "d": {bfs: {"n": name, "k": canton, "km": distance to HB, "s": stop, "p": origins with transit,
                             "f": 1 if transit is complete, "np": 1 if no station was found, "q": search name from STATION_QUERY}}}
-> data/commute/<bfs>.json  {"pd": transit date, "t": {origin_bfs: [transit_min | null, car_min | null]}, "x": [origins without a trip]}"""
import json, math, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "commute")
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
TRANSPORT = "https://transport.opendata.ch/v1/"
OSRM = "https://routing.openstreetmap.de/routed-car/table/v1/driving/"
GEO = "https://api3.geo.admin.ch/rest/services/api/MapServer/identify"
LAYER = "ch.swisstopo.swissboundaries3d-gemeinde-flaeche.fill"
HB = (47.3779, 8.5403)                 # Zürich HB (lat, lon)
HB_SID, HB_BFS = "8503000", "261"
RADIUS = 30.0                          # km, centre of the municipality to Zürich HB
MAX_REQ = int(os.environ.get("MAX_REQ", "3000"))
# Time budget (Claude Luca 22.12.2026): work_pt.py needed ~1.6 s per timetable query, so 3000 queries take ~80 min, more than
# the 75-minute job limit; the job would be killed before anything is written. Stop transit queries after TIME_BUDGET seconds
# from the start of the script and save what was found.
TIME_BUDGET = int(os.environ.get("TIME_BUDGET", "3000"))
# Search name for destinations whose own name finds no fitting station (Claude Luca 22.12.2026, first run): Risch found the
# bus stop "Risch, Dorf", but the train station Rotkreuz lies in the municipality. Takes precedence over a stored stop.
# Villmergen: the train station Dottikon-Dintikon lies in the municipality (Claude Luca 22.12.2026, per Wikipedia; the
# polygon test in station_in() checks it). Wollerau: same name again, forces one new search with the candidate log below
# (first run stored the bus stop "Wollerau, Oswäldli" although the train station lies in the municipality).
STATION_QUERY = {"1707": "Rotkreuz", "4080": "Dottikon-Dintikon", "1323": "Wollerau"}
# Train stations accepted by exact name although the polygon test puts them just outside (Claude Luca 27.12.2026, run
# 52076761649: "Wollerau (train): outside", so the bus stop "Wollerau, Oswäldli" was stored; Wikipedia places the station in
# Wollerau, the boundary geometry was not checked). A stored stop other than this name is searched again each run.
STATION_EXACT = {"1323": "Wollerau"}
T0 = time.monotonic()
MIN_OUT = 30                           # fewer municipalities outside the canton means the boundary request went wrong
# Car matrix (Claude Luca 22.12.2026): 24 blocks of 50 x 50; a server that hangs costs ~395 s per block (5 tries with a 60 s
# timeout), ~2.6 h in all, and the job would be killed at 75 min before anything is written. Stop after CAR_FAILS failed
# blocks in a row or CAR_BUDGET seconds; car times that are missing in this run are taken from the saved files.
CAR_FAILS = 2
CAR_BUDGET = int(os.environ.get("CAR_BUDGET", "900"))


class RateLimited(Exception):
    pass


class SearchFailed(Exception):         # station search got no answer (timeout, server error): not the same as "no station"
    def __init__(self, name, centre_only=False):
        super().__init__(name)
        self.centre_only = centre_only     # only the search around the centre (x/y) failed, the name search was answered


def jget(url, tries=4):
    err = None
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise RateLimited(url)
            err = e
        except Exception as e:
            err = e
        time.sleep(4 * (a + 1))
    print("  failed:", repr(err)[:100])
    return None


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def minutes(dur):                      # "00d00:31:00" -> 31
    d, hms = dur.split("d")
    h, m, _ = hms.split(":")
    return int(d) * 1440 + int(h) * 60 + int(m)


def rings(geom):
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return [p[0] for p in polys if p and p[0]]


def centroid(geom):
    """Area centroid of the largest outer ring (lat, lon)."""
    best = None
    for ring in rings(geom):
        a = cx = cy = 0.0
        for i in range(len(ring)):
            (x1, y1), (x2, y2) = ring[i - 1][:2], ring[i][:2]
            f = x1 * y2 - x2 * y1
            a += f; cx += (x1 + x2) * f; cy += (y1 + y2) * f
        if a and (best is None or abs(a) > abs(best[0])):
            best = (a, cy / (3 * a), cx / (3 * a))
    return (best[1], best[2]) if best else None


def inside(lon, lat, geom):
    for ring in rings(geom):
        hit = False
        for i in range(len(ring)):
            (x1, y1), (x2, y2) = ring[i - 1][:2], ring[i][:2]
            if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1 + 1e-15) + x1:
                hit = not hit
        if hit:
            return True
    return False


def outside_municipalities():
    """Municipalities outside the Canton of Zurich with their centre within RADIUS km of Zürich HB (official boundaries)."""
    dla, dlo = RADIUS / 111.2 + 0.05, RADIUS / (111.2 * math.cos(math.radians(HB[0]))) + 0.05
    box = (HB[1] - dlo, HB[0] - dla, HB[1] + dlo, HB[0] + dla)
    for year in range(date.today().year, date.today().year - 3, -1):
        best = {}
        for page in range(100):
            q = {"geometryType": "esriGeometryEnvelope", "geometry": ",".join(map(str, box)), "imageDisplay": "1000,1000,96",
                 "mapExtent": ",".join(map(str, box)), "tolerance": "0", "layers": f"all:{LAYER}", "sr": "4326",
                 "returnGeometry": "true", "geometryFormat": "geojson", "offset": str(page * 50), "timeInstant": str(year)}
            res = (jget(GEO + "?" + urllib.parse.urlencode(q)) or {}).get("results") or []
            if not res:
                break
            for f in res:
                p = f.get("properties") or {}
                if p.get("objektart_lookup") not in (None, "", "gemeindegebiet", "politische_gemeinde") or not f.get("geometry"):
                    continue
                if p.get("kanton") in (None, "", "ZH") or p.get("gde_nr") is None:
                    continue
                c = centroid(f["geometry"])
                if c and km(c, HB) <= RADIUS:
                    best[str(int(p["gde_nr"]))] = {"n": p.get("gemname") or p.get("label") or "", "k": p["kanton"].lower(),
                                                   "c": c, "geom": f["geometry"]}
        print(f"outside the canton, year {year}: {len(best)} municipalities within {RADIUS:g} km")
        if len(best) >= MIN_OUT:
            return best
    sys.exit("no current boundaries from geo.admin.ch")


def timetable_change(day):
    """Latest Swiss timetable change on or before day: Sunday after the second Saturday in December (2026: 13.12.)."""
    for y in (day.year, day.year - 1):
        d1 = date(y, 12, 1)
        ch = d1 + timedelta(days=(5 - d1.weekday()) % 7 + 8)
        if ch <= day:
            return ch


def make_queue(order, due, todo):
    """Transit queue (Claude Luca 25.12.2026): due destinations that are still incomplete first (otherwise a half-done
    destination such as Bassersdorf waits until all others are complete), then the incomplete ones nearest first, then
    the remaining due ones in their order (oldest timetable first)."""
    return ([b for b in due if todo(b)] + [b for b in order if b not in due and todo(b)]
            + [b for b in due if not todo(b)])


def festive(d):
    """Christmas to Epiphany (20.12.-06.01.): reduced peak-hour timetable and school holidays, not a typical commuting day
    (Claude Luca 24.12.2026: all transit times were queried for Tuesday 29.12.2026). d: date or ISO string."""
    if isinstance(d, str):
        d = date.fromisoformat(d)
    return (d.month == 12 and d.day >= 20) or (d.month == 1 and d.day <= 6)


def query_day(today):
    """Next Tuesday after today; if it falls between 20.12. and 06.01., the first Tuesday after 06.01."""
    day = today + timedelta(days=(1 - today.weekday()) % 7 or 7)
    while festive(day):
        day += timedelta(days=7)
    return day


def transit_days(today):
    """The two Tuesdays on which update-data.py and work_pt.py ask the timetable: never 20.12.-06.01., two weeks apart (or the first
    Tuesday after the holidays), and both in the same timetable year, so an old trip cannot win over the current one (30.12.2026:
    times for 08.12.2026, before the change of 13.12., were still shown)."""
    def pair(t):
        a = query_day(t)
        b = a + timedelta(days=14)
        while festive(b):
            b += timedelta(days=7)
        return [a, b]
    days = pair(today)
    change = timetable_change(days[1])
    return pair(change) if days[0] < change else days


def station_in(name, geom, query=None, centre=None, exact=None):
    """A station inside the municipality, preferring train stations (as update-data.py origin_stop). If the name finds
    nothing inside, the stations nearest to the centre (lat, lon) are tried (stops named after a village, e.g. Nussbaumen
    in Obersiggenthal; Claude Luca 22.12.2026), also when the name finds no train station inside (Wollerau: only a bus stop
    was stored, Claude Luca 22.12.2026). With a search name (STATION_QUERY) every candidate is printed. exact
    (STATION_EXACT): a train station with exactly this name counts as inside."""
    base = re.sub(r"\s*\((\w+)\)", r" \1", name)
    cands, seen, failed, cfail = [], set(), False, False
    qs = [{"query": q, "type": "station"} for q in dict.fromkeys([query] if query else [base, re.split(r"[\s(.,-]", base)[0]])]
    if centre:
        qs.append({"x": f"{centre[0]:.5f}", "y": f"{centre[1]:.5f}", "type": "station"})
    for q in qs:
        if "x" in q and (failed or any(st.get("icon") == "train" for st in cands)):
            break
        d = jget(TRANSPORT + "locations?" + urllib.parse.urlencode(q))
        if d is None:
            if "x" in q:
                cfail = True
            else:
                failed = True
            d = {}
        for st in d.get("stations") or []:
            c = st.get("coordinate") or {}
            x, y = c.get("x"), c.get("y")
            if not st.get("id") or st["id"] in seen or x is None or y is None:
                continue
            seen.add(st["id"])
            lat, lon = (x, y) if x > y else (y, x)
            ins = inside(lon, lat, geom) or (exact is not None and st.get("icon") == "train" and st.get("name") == exact)
            if query:
                print(f"    candidate {st.get('name')} ({st.get('icon')}): {'inside' if ins else 'outside'}")
            if ins:
                cands.append(st)
        time.sleep(0.2)
    train = [st for st in cands if st.get("icon") == "train"]
    # a query without an answer and no train station: the failed query may have found the train station, and a stop once
    # stored is kept in every later run (Claude Luca 22.12.2026), so search again next run instead of keeping a bus stop
    if failed and not train:
        raise SearchFailed(name)
    # only the centre search failed (Claude Luca 22.12.2026): search again next run, but this does not count towards "3 searches
    # in a row without an answer" - the 3 places without a stop would otherwise stop every transit query each night if the API
    # refuses x/y. Also with a bus stop from the name search (Claude Luca 23.12.2026, Wollerau): the failed centre search may
    # have found the train station, and a stop returned here is stored and never searched again (main: o["q"] == sq)
    if cfail and not train:
        raise SearchFailed(name, centre_only=True)
    st = (train or cands or [None])[0]
    return (st["id"], st["name"]) if st else (None, None)


def car_matrix(orig, dest):
    """orig, dest: {bfs: (lat, lon)} -> {dest: {orig: minutes}}; blocks of 50 x 50 points (server table limit)."""
    out = {d: {} for d in dest}
    ok, dk = list(orig), list(dest)
    t0, failed = time.monotonic(), 0
    for i in range(0, len(ok), 50):
        for j in range(0, len(dk), 50):
            # also stop at TIME_BUDGET since the job start (the station search runs first; Claude Luca 24.12.2026)
            if failed >= CAR_FAILS or time.monotonic() - t0 >= CAR_BUDGET or time.monotonic() - T0 >= TIME_BUDGET:
                print(f"  car matrix stopped ({failed} failed blocks in a row, {round(time.monotonic() - t0)} s); saved car times kept")
                return out
            so, de = ok[i:i + 50], dk[j:j + 50]
            pts = [orig[b] for b in so] + [dest[b] for b in de]
            url = (OSRM + ";".join(f"{lo:.5f},{la:.5f}" for la, lo in pts) + "?sources=" + ";".join(map(str, range(len(so)))) +
                   "&destinations=" + ";".join(str(len(so) + k) for k in range(len(de))))
            d = None
            for a in range(5):
                try:
                    d = jget(url, tries=1)
                except RateLimited:
                    d = None
                if d and d.get("code") == "Ok":
                    break
                time.sleep(5 * (a + 1))
            else:
                print("  car block failed", i, j)
                failed += 1
                continue
            failed = 0
            for b, row in zip(so, d["durations"]):
                for t, v in zip(de, row):
                    if v is not None:
                        out[t][b] = round(v / 60)
            time.sleep(2)
    print(f"  car matrix complete ({round(time.monotonic() - t0)} s)")    # duration in every log (Claude Luca 22.12.2026)
    return out


def load(path, default):
    try:
        return json.load(open(path))
    except Exception:
        return default


def main():
    zh = json.load(open(os.path.join(HERE, "data", "zh.json")))
    feat = json.load(open(os.path.join(HERE, "data", "features_ch.json")))["byBfs"]
    names = {f["id"]: f["properties"]["name"] for f in zh["geo"]["features"]}
    origins = {b: v["sid"] for b, v in zh["transit"].items() if v.get("sid")}
    origins[HB_BFS] = HB_SID
    pts = {b: (feat[b]["lat"], feat[b]["lon"]) for b in names if b in feat and feat[b].get("lat") is not None}
    os.makedirs(OUT, exist_ok=True)
    old = load(os.path.join(OUT, "index.json"), {"d": {}}).get("d", {})

    # destinations: every Zurich municipality, plus the ones outside within RADIUS km
    dest = {}
    for b, n in names.items():
        c = pts.get(b) or (zh["transit"].get(b) or {}).get("lat") and (zh["transit"][b]["lat"], zh["transit"][b]["lon"])
        if not c:
            continue
        sid = origins.get(b)
        stop = "Zürich HB" if b == HB_BFS else (zh["transit"].get(b) or {}).get("stop")
        dest[b] = {"n": n, "k": "zh", "c": c, "sid": sid, "s": stop}
    # HTTP 429 during the station search, or 3 searches in a row without an answer (Claude Luca 22.12.2026): stop searching
    # and querying transport.opendata.ch this run, keep going and save what was found
    limited, sfails = None, 0
    for b, v in outside_municipalities().items():
        c = (feat[b]["lat"], feat[b]["lon"]) if b in feat and feat[b].get("lat") is not None else v["c"]
        o = old.get(b) or {}
        w, sq = False, STATION_QUERY.get(b)
        ex = STATION_EXACT.get(b)
        if o.get("sid") and o.get("q") == sq and (ex is None or o.get("s") == ex):
            sid, stop = o.get("sid"), o.get("s")
        elif limited or time.monotonic() - T0 >= TIME_BUDGET:
            # time budget also here (Claude Luca 22.12.2026): failures alternating with answers never reach "3 in a row"
            limited = limited or f"time budget ({TIME_BUDGET // 60} min) in the station search"
            sid, stop, w = None, None, True
        else:
            try:
                sid, stop = station_in(v["n"], v["geom"], sq, c, ex)
                sfails = 0
                print(f"  station for {v['n']}: {stop or 'none'}" + (f" (search name {sq})" if sq else ""))
            except RateLimited:
                limited = "rate limit (HTTP 429) in the station search"
                sid, stop, w = None, None, True
            except SearchFailed as e:
                sid, stop, w = None, None, True
                print(f"  station for {v['n']}: no answer" + (" (centre search)" if e.centre_only else ""))
                if not e.centre_only:      # a failing centre search alone does not count (Claude Luca 22.12.2026)
                    sfails += 1
                    if sfails >= 3:
                        limited = "3 station searches in a row without an answer"
        # "w": station not searched yet (rate limit, no answer) - must not be shown as "no station" (np); the next run searches again
        if w and o.get("sid"):         # new search for a fixed name not finished: keep the stored stop until next run
            sid, stop, w, sq = o.get("sid"), o.get("s"), False, o.get("q")
        # "reset": a different stop than the stored one, so the stored transit times belong to the old stop
        dest[b] = {"n": v["n"], "k": v["k"], "c": c, "sid": sid, "s": stop, "w": w, "q": sq,
                   "reset": bool(o.get("sid")) and sid != o.get("sid")}
    order = sorted(dest, key=lambda b: km(dest[b]["c"], HB))
    print(f"destinations: {len(dest)} ({sum(v['k'] == 'zh' for v in dest.values())} in the canton), origins: {len(origins)}")

    # car: complete every run
    car = car_matrix({b: pts[b] for b in origins if b in pts}, {b: dest[b]["c"] for b in dest})

    # transit: continue where earlier runs stopped
    day = query_day(date.today())    # next Tuesday outside 20.12.-06.01.
    files = {b: load(os.path.join(OUT, b + ".json"), {}) for b in dest}
    pt = {b: {o: v[0] for o, v in (files[b].get("t") or {}).items() if v and v[0] is not None} for b in dest}
    miss = {b: set(files[b].get("x") or []) for b in dest}
    pdate = {b: files[b].get("pd") for b in dest}
    for b in dest:
        if dest[b].get("reset"):
            print(f"stop for {dest[b]['n']} changed to {dest[b]['s']}: transit times cleared")
            pt[b], miss[b], pdate[b] = {}, set(), None
    todo = lambda b: [o for o in sorted(origins, key=int) if o not in pt[b] and o not in miss[b]] if dest[b]["sid"] else []
    # Yearly refresh (Claude Luca 22.12.2026): a destination is due when its timetable date lies before the latest timetable
    # change for the query day (not by age, which fell due before the change), only destinations with a stop and a date
    # (Dorf has none). Incomplete destinations first, then the due ones oldest first, several per run until a budget ends.
    # A due destination is emptied only when its turn comes, so the others keep their times; its date moves to the query day
    # then, so a run stopped halfway continues it next run instead of emptying it again.
    # change on or before today, not the query day (Claude Luca 22.12.2026): the week before the change the API may not
    # have the new timetable yet; empty answers would mark every origin "x" and the destination as done until next year
    change = timetable_change(date.today()).isoformat()
    # times queried for a day between 20.12. and 06.01. (festive timetable, Claude Luca 24.12.2026) are due as well
    due = sorted((x for x in dest if dest[x]["sid"] and pdate[x] and (pdate[x] < change or festive(pdate[x]))),
                 key=lambda x: (pdate[x], order.index(x)))
    queue = make_queue(order, due, todo)
    used, fails, stopped = 0, 0, limited

    def budget():
        if used >= MAX_REQ:
            return "request budget"
        if time.monotonic() - T0 >= TIME_BUDGET:
            return f"time budget ({TIME_BUDGET // 60} min)"

    try:
        if limited:                    # transport.opendata.ch is already limiting: no timetable queries this run
            raise StopIteration
        for b in queue:
            if b in due:
                stopped = budget()
                if stopped:
                    raise StopIteration
                print(f"recomputing transit to {dest[b]['n']} (timetable {pdate[b]}, change {change}, query day {day})")
                pt[b], miss[b], pdate[b] = {}, set(), day.isoformat()
            for o in todo(b):
                stopped = budget()
                if stopped:
                    raise StopIteration
                if o == b:
                    pt[b][o] = 0
                    continue
                r = jget(TRANSPORT + "connections?" + urllib.parse.urlencode(
                    {"from": origins[o], "to": dest[b]["sid"], "date": day.isoformat(), "time": "07:00", "limit": 16}))
                used += 1
                if r is None:
                    fails += 1
                    if fails >= 20:
                        stopped = "20 failed requests in a row"
                        raise StopIteration
                    continue
                fails = 0
                cons = []
                for c in r.get("connections") or []:
                    dep = ((c.get("from") or {}).get("departure") or "")[11:16]
                    if c.get("duration") and dep:
                        cons.append((minutes(c["duration"]), dep))
                peak = [c for c in cons if "07:00" <= c[1] < "08:00"]
                if peak or cons:
                    pt[b][o] = min(peak or cons)[0]
                else:
                    miss[b].add(o)
                pdate[b] = day.isoformat()
                time.sleep(0.3)
    except StopIteration:
        pass
    except RateLimited:
        stopped = "rate limit (HTTP 429)"

    index = {}
    for b in dest:
        # a car time missing in this run (OSRM block failed or stopped) keeps the saved one instead of becoming null
        oldcar = {o: v[1] for o, v in (files[b].get("t") or {}).items() if v and len(v) > 1 and v[1] is not None}
        carb = {**oldcar, **car[b]}
        t = {o: [pt[b].get(o), carb.get(o)] for o in sorted(set(pt[b]) | set(carb), key=int)}
        for o in origins:
            if o == b:
                t[o] = [0, 0]
        json.dump({"pd": pdate[b], "t": t, "x": sorted(miss[b], key=int)}, open(os.path.join(OUT, b + ".json"), "w"),
                  ensure_ascii=False, separators=(",", ":"))
        index[b] = {"n": dest[b]["n"], "k": dest[b]["k"], "km": round(km(dest[b]["c"], HB), 1), "s": dest[b]["s"],
                    "sid": dest[b]["sid"], "p": sum(1 for o in t if t[o][0] is not None), "c": sum(1 for o in t if t[o][1] is not None)}
        if dest[b].get("q") and dest[b]["sid"]:
            index[b]["q"] = dest[b]["q"]            # stop found with STATION_QUERY (kept until the search name changes)
        if not dest[b]["sid"] and not dest[b].get("w"):
            index[b]["np"] = 1                      # no station found: car only
        if dest[b]["sid"] and not todo(b):
            index[b]["f"] = 1                       # transit complete (origins without a trip, "x", no longer count as missing)
    done = sum(1 for b in dest if dest[b]["sid"] and not todo(b))
    meta = {"updated": date.today().isoformat(), "window": "07:00-08:00 (Tuesday)", "radiusKm": RADIUS, "origins": len(origins),
            "destinations": len(dest), "transitComplete": done,
            "source": "transport.opendata.ch (timetable), routing.openstreetmap.de (OSRM, OpenStreetMap), swisstopo swissBOUNDARIES3D"}
    json.dump({"meta": meta, "d": index}, open(os.path.join(OUT, "index.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"transit requests this run: {used}; destinations complete: {done}/{len(dest)}" + (f"; stopped: {stopped}" if stopped else ""))
    print("no station found:", [dest[b]["n"] for b in dest if not dest[b]["sid"] and not dest[b].get("w")] or "none")
    if any(dest[b].get("w") for b in dest):
        print("station search not finished (" + (limited or "no answer") + "):", [dest[b]["n"] for b in dest if dest[b].get("w")])
    for b in ("230", "1711"):
        if b in dest:
            print(f"  {dest[b]['n']}: Adliswil {pt[b].get('131')} min transit, {car[b].get('131')} min car (this run)")
    # Aargau as origin (commute_ag.py, Luca 1.1.2027): only when every Zurich destination is done, with what is left of the budget.
    # The Zurich files are written above; an error there must not keep them from being committed.
    if stopped is None and used < MAX_REQ:
        try:
            import commute_ag
            commute_ag.run(sys.modules[__name__], {b: v["c"] for b, v in dest.items()}, MAX_REQ - used, TIME_BUDGET)
        except Exception as e:
            print("::warning::commute_ag failed:", repr(e)[:200])
    else:
        print("Aargau origins: not this run, Zurich destinations come first")


if __name__ == "__main__":
    main()
