#!/usr/bin/env python3
"""Drive times (off-peak, OSRM / OpenStreetMap, routing.openstreetmap.de) from every Zurich and Aargau
municipality (dwelling-weighted point) to Zürich HB, Zürich Flughafen and the regional centres Winterthur, Baden, Aarau, Zug;
Aargau also to Basel SBB, Luzern and Olten. "python3 car_times.py extra" asks only these three and keeps all other values.
-> data/car_times.json {bfs: {"Zürich HB": min, "Winterthur": min, ...}}"""
import json, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
DEST = {"Zürich HB": (47.3779, 8.5403), "Winterthur": (47.5003, 8.7237), "Baden": (47.4764, 8.3077), "Zürich Flughafen": (47.4502, 8.5622),
        "Aarau": (47.3913, 8.0513), "Zug": (47.1736, 8.5150)}
DEST_AG = {"Basel": (47.5474, 7.5896), "Luzern": (47.0502, 8.3102), "Olten": (47.3519, 7.9077)}
PATH = os.path.join(HERE, "data", "car_times.json")
def table(pts, dest, out):
    names = list(dest)
    for i in range(0, len(pts), 90):
        part = pts[i:i + 90]
        coords = ";".join(f"{dest[n][1]},{dest[n][0]}" for n in names) + ";" + ";".join(f"{lo},{la}" for _, la, lo in part)
        url = ("https://routing.openstreetmap.de/routed-car/table/v1/driving/" + coords +
               "?destinations=" + ";".join(str(k) for k in range(len(names))) +
               "&sources=" + ";".join(str(len(names) + k) for k in range(len(part))))
        for a in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                    d = json.loads(r.read())
                if d.get("code") == "Ok":
                    break
            except Exception as e:
                print("retry", a, repr(e)[:80])
            time.sleep(5 * (a + 1))
        else:
            raise SystemExit("routing failed")
        for (b, _, _), row in zip(part, d["durations"]):
            out.setdefault(b, {}).update({n: (round(v / 60) if v is not None else None) for n, v in zip(names, row)})
        time.sleep(2)
def main():
    extra = "extra" in sys.argv[1:]
    f = json.load(open(os.path.join(HERE, "data", "features_ch.json")))["byBfs"]
    pts = [(b, v["lat"], v["lon"]) for b, v in f.items() if v.get("canton") in ("zh", "ag") and v.get("lat") is not None]
    out = json.load(open(PATH)) if extra else {}
    if not extra:
        table(pts, DEST, out)
    table([p for p in pts if f[p[0]]["canton"] == "ag"], DEST_AG, out)
    print(len(out), {k: out.get(k) for k in ("118", "4229", "261", "4001")})
    json.dump(out, open(PATH, "w"), ensure_ascii=False, separators=(",", ":"))
if __name__ == "__main__":
    main()
