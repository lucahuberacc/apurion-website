#!/usr/bin/env python3
"""Public transport from each Aargau municipality's main stop to Zürich HB (next Tuesday 07:00-07:59)
-> data/ag_pt.json {bfs: {zhMin, zhPerHour, zhTrains, stop}}. Same method as the Zurich map."""
import json, os, re, time, urllib.parse, urllib.request
from datetime import date, timedelta
HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def jget(u, tries=3):
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:
            time.sleep(3 * (a + 1)); err = e
    raise err
TRAIN = ("S", "IR", "IC", "RE", "R", "ICE", "EC", "TGV", "PE", "SN")
def main():
    f = json.load(open(os.path.join(HERE, "data", "features_ch.json")))["byBfs"]
    d = date.today(); d += timedelta(days=(1 - d.weekday()) % 7 or 7)
    out = {}
    for b, v in f.items():
        if v.get("canton") != "ag" or v.get("lat") is None:
            continue
        try:
            st = jget(f"https://transport.opendata.ch/v1/locations?x={v['lat']:.5f}&y={v['lon']:.5f}&type=station")
            sts = [s for s in st.get("stations", []) if s.get("id")]
            if not sts:
                continue
            s = sts[0]
            c = jget("https://transport.opendata.ch/v1/connections?" + urllib.parse.urlencode(
                {"from": s["id"], "to": "Zürich HB", "date": d.isoformat(), "time": "07:00", "limit": 6}))
            mins, n, nt = [], 0, 0
            for con in c.get("connections", []):
                m = re.match(r"(\d+)d(\d+):(\d+)", con.get("duration") or "")
                if not m:
                    continue
                mins.append(int(m.group(1)) * 1440 + int(m.group(2)) * 60 + int(m.group(3)))
                if "T07:" in ((con.get("from") or {}).get("departure") or ""):
                    n += 1
                    first = next((x for x in con.get("sections", []) if x.get("journey")), None)
                    if first and (first["journey"].get("category") or "") in TRAIN:
                        nt += 1
            if mins:
                out[b] = {"zhMin": min(mins), "zhPerHour": n, "zhTrains": nt, "stop": s["name"]}
        except Exception as e:
            print("failed", b, repr(e)[:80])
        time.sleep(0.8)
    print("done", len(out))
    for b in ("4196", "4229", "4236", "4001"):
        print(b, out.get(b))
    json.dump(out, open(os.path.join(HERE, "data", "ag_pt.json"), "w"), ensure_ascii=False, separators=(",", ":"))
if __name__ == "__main__":
    main()
