#!/usr/bin/env python3
"""Location inputs that exist for every Swiss municipality, for the price model that should later
cover cantons without official municipal prices. Output: data/features.json {bfs: {...}}.

Sources (all open):
- Lakes: OpenStreetMap via Overpass (natural=water, water=lake, > 0.5 km²) – © OpenStreetMap contributors, ODbL
- Elevation: swisstopo height service
- Building age: Federal Register of Buildings and Dwellings (GWR), BFS public download per canton
- Car times: FOSSGIS OSRM (OpenStreetMap) to Zürich HB and a set of regional centres
- Municipality type: BFS typology 2012 (9 types), if the BFS commune API answers
Runs in GitHub Actions (manual). Each block fails independently and logs why.
"""
import csv, io, json, math, sys, time, urllib.parse, urllib.request, zipfile

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
CANTONS = sys.argv[1:] or ["zh"]


def get(url, data=None, timeout=300):
    req = urllib.request.Request(url, data=data, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def km(a, b):
    dy = (a[0] - b[0]) * 111.2
    dx = (a[1] - b[1]) * 111.2 * math.cos(math.radians(47))
    return math.hypot(dx, dy)


def rings(f):
    g = f["geometry"]
    return [p[0] for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"])]


def centroid(f):
    r = max(rings(f), key=len)
    return sum(p[1] for p in r) / len(r), sum(p[0] for p in r) / len(r)


def wgs_to_lv95(lat, lon):          # swisstopo approximate formulas (~1 m)
    p = (lat * 3600 - 169028.66) / 10000
    l = (lon * 3600 - 26782.5) / 10000
    e = 2600072.37 + 211455.93 * l - 10938.51 * l * p - 0.36 * l * p * p - 44.54 * l ** 3
    n = 1200147.07 + 308807.95 * p + 3745.25 * l * l + 76.63 * p * p - 194.56 * l * l * p + 119.79 * p ** 3
    return e, n


def main():
    D = json.load(open("data/zh.json"))
    feats = {str(f["id"]): f for f in D["geo"]["features"]}
    origin = {}
    for b, f in feats.items():
        t = D.get("transit", {}).get(b) or {}
        origin[b] = (t["lat"], t["lon"]) if t.get("lat") else centroid(f)
    out = {b: {} for b in feats}

    # ---- lakes
    try:
        lat0 = min(origin[b][0] for b in feats) - 0.1; lat1 = max(origin[b][0] for b in feats) + 0.1
        lon0 = min(origin[b][1] for b in feats) - 0.1; lon1 = max(origin[b][1] for b in feats) + 0.1
        q = f'[out:json][timeout:180];(way["natural"="water"]["water"="lake"]({lat0},{lon0},{lat1},{lon1});' \
            f'relation["natural"="water"]["water"="lake"]({lat0},{lon0},{lat1},{lon1}););out geom;'
        j = json.loads(get("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": q}).encode()))
        lakes = []
        for el in j["elements"]:
            pts = []
            if el["type"] == "way":
                pts = [(g["lat"], g["lon"]) for g in el.get("geometry", [])]
            else:
                for m in el.get("members", []):
                    if m.get("role") == "outer":
                        pts += [(g["lat"], g["lon"]) for g in m.get("geometry", [])]
            if len(pts) < 4:
                continue
            # rough area via shoelace in km
            xs = [(p[1] - pts[0][1]) * 111.2 * math.cos(math.radians(47)) for p in pts]
            ys = [(p[0] - pts[0][0]) * 111.2 for p in pts]
            area = abs(sum(xs[i] * ys[i - 1] - xs[i - 1] * ys[i] for i in range(len(pts)))) / 2
            if area >= 0.5:
                lakes.append({"name": el.get("tags", {}).get("name", "?"), "area": area, "pts": pts[::3]})
        print("lakes ≥ 0.5 km²:", [(l["name"], round(l["area"], 1)) for l in sorted(lakes, key=lambda l: -l["area"])][:15])
        for b, f in feats.items():
            o = origin[b]; best = (1e9, None)
            for l in lakes:
                d = min(km(o, p) for p in l["pts"])
                if d < best[0]:
                    best = (d, l)
            out[b]["lakeKm"] = round(best[0], 2)
            out[b]["lakeArea"] = round(best[1]["area"], 1) if best[1] else None
            # does the municipality's own area reach a lake (≥ 1 km²)?
            big = [l for l in lakes if l["area"] >= 1]
            ring = max(rings(f), key=len)[::4]
            out[b]["lakeShore"] = int(any(min(km((p[1], p[0]), q) for q in l["pts"]) < 0.3 for l in big for p in ring[::2]))
            out[b]["_lakePt"] = min(((km(o, p), p) for l in big for p in l["pts"]), default=(None, None))[1]
    except Exception as e:
        print("WARNING lakes failed:", e)

    # ---- elevation of the main stop / centre, and of the nearest lake shore (height above lake ~ view proxy)
    try:
        def h(lat, lon):
            e, n = wgs_to_lv95(lat, lon)
            return json.loads(get(f"https://api3.geo.admin.ch/rest/services/height?easting={e:.0f}&northing={n:.0f}&sr=2056"))["height"]
        for i, b in enumerate(feats):
            out[b]["elev"] = round(float(h(*origin[b])))
            lp = out[b].get("_lakePt")
            if lp and out[b].get("lakeKm", 99) < 6:
                out[b]["aboveLake"] = max(0, out[b]["elev"] - round(float(h(*lp))))
            time.sleep(0.15)
        print("elevations done")
    except Exception as e:
        print("WARNING elevation failed:", e)

    # ---- building age from the GWR (per canton download)
    try:
        for c in CANTONS:
            raw = get(f"https://public.madd.bfs.admin.ch/{c}.zip", timeout=900)
            z = zipfile.ZipFile(io.BytesIO(raw))
            name = next(n for n in z.namelist() if n.lower().startswith("gebaeude") and n.lower().endswith((".csv", ".txt")))
            with z.open(name) as fh:
                rd = csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="\t")
                print("GWR columns:", rd.fieldnames[:40])
                agg = {}
                for r in rd:
                    b = r.get("GGDENR"); w = r.get("GANZWHG") or "0"; y = r.get("GBAUJ") or ""
                    if b not in out or not w.isdigit() or int(w) == 0:
                        continue
                    a = agg.setdefault(b, {"w": 0, "new": 0, "ys": [], "sfh": 0})
                    w = int(w); a["w"] += w
                    if y.isdigit():
                        y = int(y); a["ys"].append((y, w))
                        if y >= 2010:
                            a["new"] += w
                    if r.get("GKAT") == "1021" or (r.get("GKLAS") == "1110"):
                        a["sfh"] += w
            for b, a in agg.items():
                ys = sorted(a["ys"]); tot = sum(w for _, w in ys); acc = 0; med = None
                for y, w in ys:
                    acc += w
                    if acc >= tot / 2:
                        med = y; break
                out[b].update({"dwellings": a["w"], "newShare": round(a["new"] / a["w"], 3), "medYear": med,
                               "sfhShare": round(a["sfh"] / a["w"], 3)})
            print("GWR done for", c, len(agg), "municipalities")
    except Exception as e:
        print("WARNING GWR failed:", e)

    # ---- car times to centres (OSRM table)
    try:
        centres = {"zurich": (47.3779, 8.5403), "winterthur": (47.4999, 8.7240), "baden": (47.4761, 8.3077),
                   "aarau": (47.3913, 8.0512), "zug": (47.1736, 8.5153), "luzern": (47.0502, 8.3102),
                   "basel": (47.5476, 7.5897), "olten": (47.3519, 7.9077), "schaffhausen": (47.6979, 8.6326),
                   "rapperswil": (47.2259, 8.8173), "brugg": (47.4810, 8.2085)}
        names = list(centres); bl = list(feats)
        for i in range(0, len(bl), 90):
            part = bl[i:i + 90]
            coords = [f"{centres[n][1]},{centres[n][0]}" for n in names] + [f"{origin[b][1]},{origin[b][0]}" for b in part]
            url = ("https://routing.openstreetmap.de/routed-car/table/v1/driving/" + ";".join(coords) +
                   "?sources=" + ";".join(str(len(names) + k) for k in range(len(part))) +
                   "&destinations=" + ";".join(str(k) for k in range(len(names))))
            j = json.loads(get(url))
            for k, b in enumerate(part):
                row = j["durations"][k]
                out[b]["carZurich"] = round(row[0] / 60) if row[0] is not None else None
                vals = [v for v in row if v is not None]
                out[b]["carCentre"] = round(min(vals) / 60) if vals else None
            time.sleep(1.2)
        print("car times done")
    except Exception as e:
        print("WARNING car times failed:", e)

    # ---- BFS municipality typology (9 types, 2012)
    try:
        url = "https://www.agvchapp.bfs.admin.ch/api/communes/levels?date=01-01-2026&format=csv"
        rows = list(csv.DictReader(io.StringIO(get(url).decode("utf-8-sig"))))
        print("typology columns:", list(rows[0].keys())[:30])
        col = next((c for c in rows[0] if "GDETYP" in c.upper() and "9" in c), None) or \
              next((c for c in rows[0] if "TYP" in c.upper()), None)
        idc = next(c for c in rows[0] if c.upper() in ("BFS CODE", "BFSNR", "GDENR", "BFS_NR", "BFS-NR", "IDENTIFIER") or "BFS" in c.upper())
        for r in rows:
            b = str(r.get(idc, "")).strip()
            if b in out and col:
                out[b]["type9"] = r[col]
        print("typology column used:", col, "id column:", idc)
    except Exception as e:
        print("WARNING typology failed:", e)

    for b in out:
        out[b].pop("_lakePt", None)
    json.dump({"generated": time.strftime("%Y-%m-%d"), "cantons": CANTONS,
               "sources": "OpenStreetMap contributors (ODbL) via Overpass and FOSSGIS OSRM; swisstopo; BFS GWR; BFS typology",
               "byBfs": out}, open("data/features.json", "w"), ensure_ascii=False, separators=(",", ":"))
    filled = {k: sum(1 for v in out.values() if v.get(k) is not None) for k in
              ["lakeKm", "lakeShore", "elev", "aboveLake", "newShare", "medYear", "sfhShare", "carZurich", "carCentre", "type9"]}
    print("filled:", filled)


if __name__ == "__main__":
    main()
