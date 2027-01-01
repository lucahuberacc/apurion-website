#!/usr/bin/env python3
"""Sustainability facts per municipality (ZH, AG) from open federal data.
- Heating: GWR (BFS public download), main heat source of residential buildings (GENH1), weighted by dwellings.
- Noise: BAFU sonBASE road and rail noise (day, dB(A)), cloud-optimised GeoTIFFs on data.geo.admin.ch,
  read at every residential building (highest value within ~15 m, i.e. roughly at the facade), weighted by dwellings.
  Share of dwellings at or above 60 dB(A) by day (the limit value for residential zones, ES II).
- Everyday infrastructure (OpenStreetMap via Overpass): share of homes within 800 m (about 10 minutes on foot,
  straight line) of a supermarket, primary school, kindergarten/childcare, pharmacy and doctor; straight-line
  distance from the municipality's dwelling-weighted centre to the nearest hospital and international school.
Output: data/esg.json
"""
import csv, io, json, re, sys, urllib.parse, urllib.request, zipfile
from datetime import date
import os
import numpy as np, rasterio
from rasterio.windows import from_bounds
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from esg_guard import osm_elements, write_checked   # noqa: E402

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
CANTONS = [c.lower() for c in (sys.argv[1:] or ["zh", "ag"])]
NOISE = {"road": "https://data.geo.admin.ch/ch.bafu.laerm-strassenlaerm_tag/laerm-strassenlaerm_tag/laerm-strassenlaerm_tag_2056.tif",
         "rail": "https://data.geo.admin.ch/ch.bafu.laerm-bahnlaerm_tag/laerm-bahnlaerm_tag/laerm-bahnlaerm_tag_2056.tif"}
CAT = {"7520": "gas", "7530": "oil", "7501": "hp", "7510": "hp", "7511": "hp", "7512": "hp", "7513": "hp",
       "7580": "district", "7581": "district", "7582": "district", "7540": "wood", "7541": "wood", "7542": "wood", "7543": "wood",
       "7560": "elec", "7570": "solar", "7550": "other", "7599": "other"}   # 7500 none, 7598 unknown, '' missing -> not counted

def get(u, t=900, data=None):
    with urllib.request.urlopen(urllib.request.Request(u, data=data, headers=UA), timeout=t) as r:
        return r.read()

OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"]
POI = {"supermarket": '["shop"="supermarket"]', "school": '["amenity"="school"]', "kita": '["amenity"~"^(kindergarten|childcare)$"]',
       "pharmacy": '["amenity"="pharmacy"]', "doctor": '["amenity"="doctors"]', "hospital": '["amenity"="hospital"]', "hospital2": '["healthcare"="hospital"]'}
INTL = re.compile(r"international|inter-community|\bISZL\b|\bSIS\b|british school|american school|ecole internationale", re.I)

def lv95(lat, lon):   # swisstopo approximation WGS84 -> LV95
    p, l = (lat * 3600 - 169028.66) / 10000, (lon * 3600 - 26782.5) / 10000
    return (2600072.37 + 211455.93 * l - 10938.51 * l * p - 0.36 * l * p * p - 44.54 * l ** 3,
            1200147.07 + 308807.95 * p + 3745.25 * l * l + 76.63 * p * p - 194.56 * l * l * p + 119.79 * p ** 3)

def osm(bb):
    q = "[out:json][timeout:300];(" + "".join(f"nwr{f}({bb});" for f in POI.values()) + ");out center tags;"
    for u in OVERPASS * 2:
        try:
            return osm_elements(get(u, 400, urllib.parse.urlencode({"data": q}).encode()))
        except Exception as e:
            print("overpass failed", u, repr(e)[:160])
    raise RuntimeError("all Overpass servers failed or answered incompletely")

def infra(pts, out):
    from scipy.spatial import cKDTree
    allp = [p for v in pts.values() for p in v]
    import numpy as _np
    E = _np.array([p[0] for p in allp]); N = _np.array([p[1] for p in allp])
    # bbox in WGS from LV95 extremes (rough inverse via search on corners)
    lat0, lat1, lon0, lon1 = 47.10, 47.72, 7.70, 9.00
    els = osm(f"{lat0},{lon0},{lat1},{lon1}"); print("osm elements", len(els))
    kinds = {k: [] for k in POI if k != "hospital2"}; intl = []
    for el in els:
        c = el.get("center") or ({"lat": el.get("lat"), "lon": el.get("lon")} if "lat" in el else None)
        if not c:
            continue
        t = el.get("tags", {}); xy = lv95(c["lat"], c["lon"])
        if t.get("shop") == "supermarket": kinds["supermarket"].append(xy)
        a = t.get("amenity")
        if a == "school":
            nm = t.get("name", "")
            if INTL.search(nm) or "international" in (t.get("school", "") + t.get("operator:type", "")).lower():
                intl.append((xy, nm))
            if not re.search(r"gymnasium|kantonsschule|berufs|hochschule|universit|fachhochschule|musikschule|fahrschule|sprachschule|tanzschule", nm, re.I):
                kinds["school"].append(xy)
        elif a in ("kindergarten", "childcare"): kinds["kita"].append(xy)
        elif a == "pharmacy": kinds["pharmacy"].append(xy)
        elif a == "doctors": kinds["doctor"].append(xy)
        elif a == "hospital" or t.get("healthcare") == "hospital": kinds["hospital"].append(xy)
    print({k: len(v) for k, v in kinds.items()}, "international schools", len(intl), sorted({n for _, n in intl})[:40])
    trees = {k: cKDTree(_np.array(v)) for k, v in kinds.items() if v}
    itree = cKDTree(_np.array([p for p, _ in intl])) if intl else None
    for b, plist in pts.items():
        xy = _np.array([(p[0], p[1]) for p in plist]); w = _np.array([p[2] for p in plist], dtype=float)
        d = {}
        for k in ("supermarket", "school", "kita", "pharmacy", "doctor"):
            if k in trees:
                dist, _ = trees[k].query(xy); d[k] = round(100 * float(w[dist <= 800].sum() / w.sum()), 1)
        cx, cy = float((xy[:, 0] * w).sum() / w.sum()), float((xy[:, 1] * w).sum() / w.sum())
        if "hospital" in trees:
            dist, _ = trees["hospital"].query((cx, cy)); d["hospitalKm"] = round(float(dist) / 1000, 1)
        if itree is not None:
            dist, i = itree.query((cx, cy)); d["intlKm"] = round(float(dist) / 1000, 1); d["intlName"] = intl[int(i)][1]
        out[b]["infra"] = d

def main():
    out, pts = {}, {}
    for c in CANTONS:
        z = zipfile.ZipFile(io.BytesIO(get(f"https://public.madd.bfs.admin.ch/{c}.zip")))
        kn = next((n for n in z.namelist() if n.lower().startswith("kodes")), None)
        if kn:   # log the official labels of the codes we use, to verify the mapping
            with z.open(kn) as fh:
                for r in csv.reader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="\t"):
                    if any(x in CAT or x in ("7500", "7598") for x in r[:2]):
                        print("CODE", r[:4])
        gn = next(n for n in z.namelist() if n.lower().startswith("gebaeude"))
        with z.open(gn) as fh:
            for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="\t"):
                b, w = r.get("GGDENR"), r.get("GANZWHG") or "0"
                if not b or not w.isdigit() or int(w) == 0:
                    continue
                w = int(w); a = out.setdefault(b, {"w": 0, "known": 0, "cat": {}})
                a["w"] += w; k = CAT.get(r.get("GENH1") or "")
                if k:
                    a["known"] += w; a["cat"][k] = a["cat"].get(k, 0) + w
                try:
                    pts.setdefault(b, []).append((float(r["GKODE"]), float(r["GKODN"]), w))
                except (ValueError, KeyError):
                    pass
        print("GWR", c, sum(1 for b in out), "municipalities so far")
    infra(pts, out)   # a failure stops the run; esg.json stays as it is
    # noise
    allp = [p for v in pts.values() for p in v]
    xs = np.array([p[0] for p in allp]); ys = np.array([p[1] for p in allp])
    pad = 200
    bounds = (xs.min() - pad, ys.min() - pad, xs.max() + pad, ys.max() + pad)
    for key, url in NOISE.items():
        try:
            data = get(url, 1800); print("noise", key, len(data) // 1_000_000, "MB")
            with rasterio.MemoryFile(data) as mf, mf.open() as ds:
                print(" crs", ds.crs, "res", ds.res, "dtype", ds.dtypes[0], "nodata", ds.nodata)
                win = from_bounds(*bounds, transform=ds.transform).round_offsets().round_lengths()
                arr = ds.read(1, window=win).astype("float32"); tr = ds.window_transform(win)
                if ds.nodata is not None:
                    arr[arr == ds.nodata] = 0
                arr[~np.isfinite(arr)] = 0
                rad = max(1, int(round(15 / abs(ds.res[0]))))
                print(" window", arr.shape, "radius px", rad, "max", float(arr.max()))
                for b, plist in pts.items():
                    tot = hit = 0
                    for x, y, w in plist:
                        col, row = ~tr * (x, y); col, row = int(col), int(row)
                        r0, c0 = max(0, row - rad), max(0, col - rad)
                        v = arr[r0:row + rad + 1, c0:col + rad + 1]
                        if v.size == 0:
                            continue
                        tot += w; hit += w if float(v.max()) >= 60 else 0
                    if tot:
                        out[b][key] = round(100 * hit / tot, 1)
        except Exception as e:
            raise RuntimeError(f"noise {key} failed, esg.json not replaced") from e
    res = {}
    for b, a in out.items():
        if not a["w"]:
            continue
        d = {"dw": a["w"], "known": round(100 * a["known"] / a["w"], 1)}
        if a["known"]:
            d["heat"] = {k: round(100 * v / a["known"], 1) for k, v in sorted(a["cat"].items())}
            d["fossil"] = round(d["heat"].get("oil", 0) + d["heat"].get("gas", 0), 1)
        for k in NOISE:
            if k in a:
                d[k] = a[k]
        if a.get("infra"):
            d["infra"] = a["infra"]
        res[b] = d
    for b in ["261", "230", "191", "4001"]:
        print("SAMPLE", b, res.get(b))
    write_checked({"generated": date.today().isoformat(), "byBfs": res})   # compares with the old file, aborts instead of writing bad data
    print("written", len(res))

if __name__ == "__main__":
    main()
