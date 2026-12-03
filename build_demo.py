#!/usr/bin/env python3
"""Compact data file for the demo page (index.html): only published, sourced values for the
Canton of Zurich. Built from data/zh.json (update-data.py). Output: data/demo.json"""
import json
d = json.load(open("data/zh.json"))
names = {f["id"]: f["properties"]["name"] for f in d["geo"]["features"]}
ty = max(int(y) for v in d["tax"].values() for y in v)
out = {}
for b, n in names.items():
    m = {"n": n}
    for t in ("etw", "efh"):
        s = d["prices"][t].get(b)
        if s:
            m[t] = {y: v for y, v in s.items() if int(y) >= 2010}
    tx = d["tax"].get(b, {})
    if str(ty) in tx:
        m["tax"] = tx[str(ty)]
    tr = d["transit"].get(b)
    if tr and tr.get("min") is not None:
        m["pt"] = {"min": tr["min"], "ph": tr.get("perHour"), "stop": tr.get("stop"), "tr": tr.get("transfers")}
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
            "photos": "Wikimedia Commons (Urheber und Lizenz beim Foto)"}}
json.dump({"meta": meta, "m": out}, open("data/demo.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), "municipalities")
