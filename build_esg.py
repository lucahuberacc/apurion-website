#!/usr/bin/env python3
"""Sustainability facts per municipality (ZH, AG) from open federal data.
- Heating: GWR (BFS public download), main heat source of residential buildings (GENH1), weighted by dwellings.
- Noise: BAFU sonBASE road and rail noise (day, dB(A)), cloud-optimised GeoTIFFs on data.geo.admin.ch,
  read at every residential building (highest value within ~15 m, i.e. roughly at the facade), weighted by dwellings.
  Share of dwellings at or above 60 dB(A) by day (the limit value for residential zones, ES II).
Output: data/esg.json
"""
import csv, io, json, sys, urllib.request, zipfile
from datetime import date
import numpy as np, rasterio
from rasterio.windows import from_bounds

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
CANTONS = [c.lower() for c in (sys.argv[1:] or ["zh", "ag"])]
NOISE = {"road": "https://data.geo.admin.ch/ch.bafu.laerm-strassenlaerm_tag/laerm-strassenlaerm_tag/laerm-strassenlaerm_tag_2056.tif",
         "rail": "https://data.geo.admin.ch/ch.bafu.laerm-bahnlaerm_tag/laerm-bahnlaerm_tag/laerm-bahnlaerm_tag_2056.tif"}
CAT = {"7520": "gas", "7530": "oil", "7501": "hp", "7510": "hp", "7511": "hp", "7512": "hp", "7513": "hp",
       "7580": "district", "7581": "district", "7582": "district", "7540": "wood", "7541": "wood", "7542": "wood", "7543": "wood",
       "7560": "elec", "7570": "solar", "7550": "other", "7599": "other"}   # 7500 none, 7598 unknown, '' missing -> not counted

def get(u, t=900):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r:
        return r.read()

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
            print("WARNING noise", key, repr(e)[:200])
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
        res[b] = d
    for b in ["261", "230", "191", "4001"]:
        print("SAMPLE", b, res.get(b))
    json.dump({"generated": date.today().isoformat(), "byBfs": res}, open("data/esg.json", "w"), separators=(",", ":"))
    print("written", len(res))

if __name__ == "__main__":
    main()
