#!/usr/bin/env python3
"""Public transport to the quickest of the two nearest regional centres (Winterthur, Baden, Aarau, Zug), for every Zurich and Aargau
municipality: main stop near the municipal point, fastest trip leaving 07:00-07:59 next Tuesday.
-> data/regional_pt.json {bfs: {c: centre, min: minutes, ph: connections per hour}}"""
import json, math, os, re, time, urllib.parse, urllib.request
from datetime import date, timedelta
HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
CENTRES = {"Winterthur": (47.5003, 8.7237), "Baden": (47.4764, 8.3077), "Aarau": (47.3913, 8.0513), "Zug": (47.1736, 8.5150)}
def jget(u, tries=3):
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:
            err = e; time.sleep(3 * (a + 1))
    raise err
def km(a, b):
    return math.hypot((a[0] - b[0]) * 111.2, (a[1] - b[1]) * 111.2 * math.cos(math.radians(47.3)))
def main():
    f = json.load(open(os.path.join(HERE, "data", "features_ch.json")))["byBfs"]
    d = date.today(); d += timedelta(days=(1 - d.weekday()) % 7 or 7)
    out = {}
    for b, v in f.items():
        if v.get("canton") not in ("zh", "ag") or v.get("lat") is None:
            continue
        o = (v["lat"], v["lon"]); near = sorted(CENTRES, key=lambda n: km(o, CENTRES[n]))
        if km(o, CENTRES[near[0]]) < 2.5:
            out[b] = {"c": near[0], "min": 0, "ph": None}; continue
        try:
            st = jget(f"https://transport.opendata.ch/v1/locations?x={o[0]:.5f}&y={o[1]:.5f}&type=station")
            sts = [s for s in st.get("stations", []) if s.get("id")]
            if not sts:
                continue
            best = None
            for c in near[:2]:                      # the two nearest by distance; keep the faster by train
                con = jget("https://transport.opendata.ch/v1/connections?" + urllib.parse.urlencode(
                    {"from": sts[0]["id"], "to": c, "date": d.isoformat(), "time": "07:00", "limit": 6}))
                mins, n = [], 0
                for x in con.get("connections", []):
                    m = re.match(r"(\d+)d(\d+):(\d+)", x.get("duration") or "")
                    if m:
                        mins.append(int(m.group(1)) * 1440 + int(m.group(2)) * 60 + int(m.group(3)))
                        n += "T07:" in ((x.get("from") or {}).get("departure") or "")
                if mins and (best is None or min(mins) < best["min"]):
                    best = {"c": c, "min": min(mins), "ph": n}
                time.sleep(0.8)
            if best:
                out[b] = best
        except Exception as e:
            print("failed", b, repr(e)[:80])
    print("done", len(out), {k: out.get(k) for k in ("4229", "4196", "4001", "2", "261", "54")})
    json.dump(out, open(os.path.join(HERE, "data", "regional_pt.json"), "w"), separators=(",", ":"))
if __name__ == "__main__":
    main()
