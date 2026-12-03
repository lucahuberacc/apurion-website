#!/usr/bin/env python3
"""Compact data file for the demo page (index.html): only published, sourced values for the
Canton of Zurich. Built from data/zh.json (update-data.py). Output: data/demo.json"""
import json
d = json.load(open("data/zh.json"))
names = {f["id"]: f["properties"]["name"] for f in d["geo"]["features"]}
ty = max(int(y) for v in d["tax"].values() for y in v)
try:
    car = json.load(open("data/car_times.json"))
except Exception:
    car = {}
out = {}
for b, n in names.items():
    m = {"n": n}
    for t in ("etw", "efh"):
        s = d["prices"][t].get(b)
        if s:
            m[t] = {y: v for y, v in s.items() if int(y) >= 2008}
    tx = d["tax"].get(b, {})
    if str(ty) in tx:
        m["tax"] = tx[str(ty)]
    tr = d["transit"].get(b)
    if tr and tr.get("min") is not None:
        m["pt"] = {"min": tr["min"], "ph": tr.get("perHour"), "stop": tr.get("stop"), "tr": tr.get("transfers")}
    if isinstance(car.get(b), dict) and car[b].get("Zürich HB") is not None:
        m["car"] = car[b]["Zürich HB"]
    ph = d["photos"].get(b)
    if ph:
        m["ph"] = ph
    out[b] = m
meta = {
    "updated": d["updated"], "taxYear": ty,
    "priceYears": [min(int(y) for t in ("etw", "efh") for v in d["prices"][t].values() for y in v),
                   max(int(y) for t in ("etw", "efh") for v in d["prices"][t].values() for y in v)],
    "transit": d["transitMeta"],
    "src": {"prices": "Statistisches Amt des Kantons Zürich, Handänderungsstatistik: Median der Verkaufspreise (nur Jahre mit genügend Verkäufen)",
            "tax": "Statistisches Amt des Kantons Zürich: Steuerfuss natürliche Personen ohne Kirchensteuer",
            "transit": "Schweizer ÖV-Fahrplan (transport.opendata.ch): schnellste Verbindung mit Abfahrt 07:00–08:00 an einem Dienstag",
            "car": "OpenStreetMap-Routing (FOSSGIS), Fahrzeit ohne Verkehr ab dem Zentrum der Gemeinde bis Zürich HB",
            "photos": "Wikimedia Commons (Urheber und Lizenz beim Foto)"}}
# simplified outlines for the start-page map (SVG coordinates, width 1000)
import math
feats = d["geo"]["features"]
lons = [c[0] for f in feats for poly in (f["geometry"]["coordinates"] if f["geometry"]["type"] == "MultiPolygon" else [f["geometry"]["coordinates"]]) for ring in poly for c in ring]
lats = [c[1] for f in feats for poly in (f["geometry"]["coordinates"] if f["geometry"]["type"] == "MultiPolygon" else [f["geometry"]["coordinates"]]) for ring in poly for c in ring]
k = math.cos(math.radians(sum(lats) / len(lats)))
W = 1000; sx = W / ((max(lons) - min(lons)) * k); H = round((max(lats) - min(lats)) * sx)
def pt(c): return (round((c[0] - min(lons)) * k * sx, 1), round((max(lats) - c[1]) * sx, 1))
shapes = {}
for f in feats:
    polys = f["geometry"]["coordinates"] if f["geometry"]["type"] == "MultiPolygon" else [f["geometry"]["coordinates"]]
    parts = []
    for poly in polys:
        ring = [pt(c) for c in poly[0]]
        keep = [ring[0]]
        for q in ring[1:]:
            if abs(q[0] - keep[-1][0]) + abs(q[1] - keep[-1][1]) >= 2.2: keep.append(q)
        if len(keep) >= 4: parts.append("M" + "L".join(f"{x:g},{y:g}" for x, y in keep) + "Z")
    shapes[f["id"]] = "".join(parts)
meta["map"] = {"w": W, "h": H}
json.dump({"meta": meta, "m": out, "shapes": shapes}, open("data/demo.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), "municipalities")
