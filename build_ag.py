#!/usr/bin/env python3
"""Aargau map layer: municipality boundaries (swisstopo) + model estimates -> data/ag.json.

Estimates come from data/ag_estimates.json (price model, see project notes); public transport
and income come from data/features_ch.json. Nothing here is an official price.
"""
import importlib.util, json, os, urllib.parse
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("upd", os.path.join(HERE, "update-data.py"))
upd = importlib.util.module_from_spec(spec); spec.loader.exec_module(upd)

BBOX = (7.70, 47.13, 8.47, 47.63)          # Canton of Aargau (lon/lat)


def fetch(year):
    best = {}
    for page in range(300):
        q = {"geometryType": "esriGeometryEnvelope", "geometry": ",".join(map(str, BBOX)),
             "imageDisplay": "1000,1000,96", "mapExtent": ",".join(map(str, BBOX)),
             "tolerance": "0", "layers": f"all:{upd.LAYER}", "sr": "4326",
             "returnGeometry": "true", "geometryFormat": "geojson", "offset": str(page * 50),
             "timeInstant": str(year)}
        res = json.loads(upd.get(upd.GEO + "?" + urllib.parse.urlencode(q))).get("results", [])
        if not res:
            break
        for f in res:
            p = f.get("properties") or {}
            if p.get("kanton") and p.get("kanton") != "AG":
                continue
            if p.get("objektart_lookup") not in (None, "", "gemeindegebiet", "politische_gemeinde"):
                continue
            bfs = upd.num(p.get("gde_nr") or p.get("bfs_nummer"))
            if bfs is None or not 4001 <= bfs <= 4400 or not f.get("geometry"):
                continue
            bfs = str(int(bfs)); jahr = upd.num(p.get("jahr")) or 0
            if bfs not in best or jahr > best[bfs][0]:
                best[bfs] = (jahr, f)
    print(f"AG boundaries {year}: {len(best)}")
    return best


def main():
    est = json.load(open(os.path.join(HERE, "data", "ag_estimates.json")))
    fch = json.load(open(os.path.join(HERE, "data", "features_ch.json")))["byBfs"]
    try:
        zpt = json.load(open(os.path.join(HERE, "data", "ag_pt.json")))
    except Exception:
        zpt = {}
    best = {}
    for y in range(date.today().year, date.today().year - 4, -1):
        best = fetch(y)
        if len(best) >= 190:
            break
    feats, info = [], {}
    for bfs, (_, f) in sorted(best.items(), key=lambda x: int(x[0])):
        p = f.get("properties") or {}
        e, x = est["est"].get(bfs), fch.get(bfs, {})
        feats.append({"type": "Feature", "id": bfs,
                      "properties": {"name": x.get("name") or p.get("gemname") or p.get("label") or ""},
                      "geometry": upd.simplify(f["geometry"])})
        info[bfs] = {k: v for k, v in {
            "etw": e and e["etw"], "efh": e and e["efh"], "land": e and e.get("land"), "pt": x.get("ptMin"), "tph": x.get("ptPerHour"),
            "centre": x.get("centre"), "inc": x.get("incMed"), "lake": x.get("lakeKm"),
            "zh": (zpt.get(bfs) or {}).get("zhMin"), "zhph": (zpt.get(bfs) or {}).get("zhPerHour")}.items() if v is not None}
    missing = sorted(set(est["est"]) - set(best))
    print("estimates without boundary:", missing or "none")
    out = {"updated": date.today().isoformat(), "level": est["level"], "method": est["method"],
           "geo": {"type": "FeatureCollection", "features": feats}, "info": info}
    with open(os.path.join(HERE, "data", "ag.json"), "w") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print("written", len(feats))


if __name__ == "__main__":
    main()
