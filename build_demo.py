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
# Reisezeiten zu weiteren Arbeitsorten (work_pt.py, car_times.py): ÖV wie nach Zürich HB, Auto ohne Verkehr
try:
    wpt = json.load(open("data/work_pt.json"))
except Exception:
    wpt = {"meta": {}, "t": {}}
WCAR = {"win": "Winterthur", "apt": "Zürich Flughafen", "zug": "Zug", "bad": "Baden"}
WHOME = {"win": "230", "apt": "62"}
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
    w = {}
    for k, cn in WCAR.items():
        p = ((wpt["t"].get(k) or {}).get(b) or {}).get("min")
        c = 0 if WHOME.get(k) == b else (car.get(b) or {}).get(cn) if isinstance(car.get(b), dict) else None
        if p is not None or c is not None:
            w[k] = [p, c]
    if w:
        m["w"] = w
    # Preisentwicklung aus den veröffentlichten Medianen, gleich wie «Wo hat sich Kaufen gelohnt?» und index.html (gGrowth):
    # Durchschnitt 2008–2010 vs. Durchschnitt der letzten drei Jahre, je mindestens zwei veröffentlichte Jahre;
    # als Veränderung pro Jahr über die Jahre zwischen den Fenstermitten (2009 bis letztes Jahr − 1)
    g = {}
    ylast = max(int(y) for t in ("etw",) for s0 in d["prices"][t].values() for y in s0)
    for t in ("etw", "efh"):
        s_ = d["prices"][t].get(b) or {}
        a = [s_[str(y)] for y in (2008, 2009, 2010) if str(y) in s_]
        z = [s_[str(y)] for y in (ylast - 2, ylast - 1, ylast) if str(y) in s_]
        if len(a) >= 2 and len(z) >= 2:
            ra = sum(a) / len(a); rz = sum(z) / len(z)
            g[t] = {"pa": round(100 * ((rz / ra) ** (1 / (ylast - 1 - 2009)) - 1), 1), "tot": round(100 * (rz / ra - 1))}
    if g:
        m["g"] = g
    ph = d["photos"].get(b)
    if ph:
        m["ph"] = ph
    out[b] = m
meta = {
    "updated": d["updated"], "taxYear": ty,
    "priceYears": [min(int(y) for t in ("etw", "efh") for v in d["prices"][t].values() for y in v),
                   max(int(y) for t in ("etw", "efh") for v in d["prices"][t].values() for y in v)],
    "transit": d["transitMeta"],
    "work": wpt["meta"],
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
meta["map"] = {"w": W, "h": H, "km": round(111.2 / sx, 5), "hb": list(pt((8.5402, 47.3782)))}  # km je Karteneinheit; Zürich HB
try:
    r = json.load(open("data/rates.json"))
    pi = r.get("priceIdx", {})
    if "EW-AP" in pi and "MW-AP" in pi:
        meta["idx"] = {"buy": {y: v for y, v in pi["EW-AP"].items() if int(y) >= 2008}, "rent": {y: v for y, v in pi["MW-AP"].items() if int(y) >= 2008},
                       "src": "Schweizerische Nationalbank, Datenwürfel plimoincha: Angebotspreise Eigentumswohnungen und Angebotsmieten Mietwohnungen, Schweiz (Wüest Partner)"}
except Exception as e:
    print("no index", e)
# Preis im Vergleich zu Lage und Steuern (Modell aus value_model.py, gerechnet in update-data.py)
for t, vals in (d.get("value") or {}).items():
    for b, v in vals.items():
        if b in out:
            ser = d["prices"][t].get(b) or {}
            last = max(int(y) for x in d["prices"][t].values() for y in x)
            lv = [ser.get(str(y)) for y in (last, last - 1, last - 2) if ser.get(str(y))]
            a = sum(lv) / len(lv) if len(lv) >= 2 else None          # gleiche Preisbasis wie im Modell
            o = {"p": v["pct"], "s": 1 if v["sig"] else 0}
            if a:  # a = tatsächliches Preisniveau, e = vom Modell erwarteter Preis, i = Preis-Leistungs-Index (100 = typisch)
                o.update(a=round(a, -3), e=round(a / (1 + v["pct"] / 100), -3), i=round(100 / (1 + v["pct"] / 100)))
            out[b].setdefault("v", {})[t] = o
if d.get("valueModel"):
    meta["vm"] = {t: {k: m[k] for k in ("n", "years", "r2_ols", "coef")} for t, m in d["valueModel"].items()}
# Durchschnittsmieten (BFS, Statistik der Schweizer Städte) für die grösseren Gemeinden
try:
    rj = json.load(open("data/rents.json"))
    for b, r in rj["m"].items():
        if b in out:
            out[b]["rent"] = {k: v for k, v in r.items() if k in ("r3", "r4")}
    meta["rent"] = {"src": rj["source"], "url": rj["url"], "period": rj["period"]}
except FileNotFoundError:
    print("no rents.json yet")
# Preis pro m² Wohnfläche (build_m2.py): Stadt Zürich gemessen, übrige Gemeinden geschätzt (Preis ÷ typische Grösse)
try:
    mj = json.load(open("data/m2.json"))
    for b, e in mj["m"].items():
        if b in out:
            o = {"v": {y: v for y, v in e["m2"].items() if int(y) >= 2008}, "k": e["k"], "s": e["s"]}
            if e.get("q"):
                o["q"], o["qk"] = e["q"], e.get("qk")
            out[b]["m2"] = o
    meta["m2"] = dict(mj["calib"], updated=mj["updated"], src=mj["source"])
except FileNotFoundError:
    print("no m2.json yet")
# Geschätzte Miete 4 Zimmer für Gemeinden ohne BFS-Mietangabe (Entscheid Luca 12.12.2026), nur für «Wo hat sich Kaufen gelohnt?»:
# 1) nächste Gemeinde mit BFS-Miete nach ÖV-Zeit bis Zürich HB und Steuerfuss (je in Standardabweichungen) – nur wenn sie
#    höchstens 5 km entfernt liegt (Abstand der Gemeindemittelpunkte); 2) sonst aus dem Preisniveau (log-lineare Regression der
#    BFS-Mieten auf das Mittel der Wohnungsmediane der letzten drei Jahre). Getrennt als m.rentE gespeichert, damit echte Werte
#    nirgends mit Schätzungen vermischt werden. Kreuzvalidierung auf den BFS-Gemeinden (12.12.2026): Nachbar ~5 %, Preisniveau ~4 % Abweichung.
import math
RENT_KM = 5.0
def _centre(g):
    pts = [p for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]) for p in poly[0]]
    return sum(p[1] for p in pts) / len(pts), sum(p[0] for p in pts) / len(pts)
cen = {f["id"]: _centre(f["geometry"]) for f in d["geo"]["features"]}
def _km(a, b):
    (la1, lo1), (la2, lo2) = cen[a], cen[b]
    return 6371 * math.hypot(math.radians(lo2 - lo1) * math.cos(math.radians((la1 + la2) / 2)), math.radians(la2 - la1))
def _lvl(m):
    s = m.get("etw") or {}
    if not s:
        return None
    y = max(int(k) for k in s)
    v = [s.get(str(z)) for z in (y, y - 1, y - 2) if s.get(str(z))]
    return sum(v) / len(v) if len(v) >= 2 else None
known = [b for b, m in out.items() if (m.get("rent") or {}).get("r4")]
if len(known) >= 10:
    def _sd(k):
        v = [m[k] for m in out.values() if m.get(k) is not None]
        mu = sum(v) / len(v)
        return math.sqrt(sum((x - mu) ** 2 for x in v) / len(v)) or 1
    ptv = [m["pt"]["min"] for m in out.values() if m.get("pt")]
    mu = sum(ptv) / len(ptv); sd_pt = math.sqrt(sum((x - mu) ** 2 for x in ptv) / len(ptv)) or 1
    sd_tax = _sd("tax")
    xs = [(math.log(_lvl(out[b])), math.log(out[b]["rent"]["r4"])) for b in known if _lvl(out[b])]
    mx, my = sum(x for x, _ in xs) / len(xs), sum(y for _, y in xs) / len(xs)
    slope = sum((x - mx) * (y - my) for x, y in xs) / sum((x - mx) ** 2 for x, _ in xs)
    nest = {"nb": 0, "px": 0}
    for b, m in out.items():
        if b in known or not m.get("etw"):
            continue
        best = None
        if m.get("pt") and m.get("tax") is not None:
            for c in known:
                k = out[c]
                if not k.get("pt") or k.get("tax") is None:
                    continue
                dd = ((m["pt"]["min"] - k["pt"]["min"]) / sd_pt) ** 2 + ((m["tax"] - k["tax"]) / sd_tax) ** 2
                if best is None or dd < best[0]:
                    best = (dd, c)
        if best and b in cen and best[1] in cen and _km(b, best[1]) <= RENT_KM:
            m["rentE"] = {"r4": out[best[1]]["rent"]["r4"], "k": "nb", "from": best[1], "km": round(_km(b, best[1]), 1)}
        elif _lvl(m):
            m["rentE"] = {"r4": round(math.exp(my + slope * (math.log(_lvl(m)) - mx)), -1), "k": "px"}
        else:
            continue
        nest[m["rentE"]["k"]] += 1
    meta["rentE"] = {"km": RENT_KM, "n": len(xs), "slope": round(slope, 3)}
    print("rent estimates:", nest)
json.dump({"meta": meta, "m": out, "shapes": shapes}, open("data/demo.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), "municipalities")
