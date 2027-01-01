#!/usr/bin/env python3
"""Compact data file for the demo page (index.html): only published, sourced values for the
Canton of Zurich. Built from data/zh.json (update-data.py). Output: data/demo.json"""
import json, math, os
from city_pt import candidates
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
CITY = candidates("data/city_pt.json")          # Olten, Schaffhausen, Rapperswil (city_pt.py), nur für nc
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
    # Verbindungen pro Stunde in die nächste Stadt (Luca 29.12.2026): Zürich HB, Winterthur, Zug, Baden, Olten, Schaffhausen oder Rapperswil, die mit dem ÖV am schnellsten
    # erreichbare; die eigene Stadt zählt nicht. [Ziel, Minuten, Abfahrten 7–8 Uhr]
    if b != "261":
        near = [(m["pt"]["min"], 0, "hb", m["pt"]["ph"])] if m.get("pt") and m["pt"].get("ph") is not None else []
        for i, k in enumerate(("win", "zug", "bad"), 1):
            p = (wpt["t"].get(k) or {}).get(b) or {}
            if p.get("min") and p.get("ph") is not None:
                near.append((p["min"], i, k, p["ph"]))
        near += [(v[b]["min"], i, k, v[b]["ph"]) for i, (k, v) in enumerate(CITY.items(), 9) if b in v]
        if near:
            x = min(near)
            m["nc"] = [x[2], x[0], x[3]]
    # Preisentwicklung wie index.html (gTrend, Entscheid Luca 12.12.2026): Trendlinie ln(Median) ~ Jahr über alle veröffentlichten
    # Jahresmediane 2008…letztes Jahr; mindestens zwei Drittel der Jahre, je eines in 2008–2010 und in den letzten drei Jahren.
    g = {}
    ylast = max(int(y) for t in ("etw",) for s0 in d["prices"][t].values() for y in s0)
    for t in ("etw", "efh"):
        s_ = d["prices"][t].get(b) or {}
        P = [(y, math.log(s_[str(y)])) for y in range(2008, ylast + 1) if s_.get(str(y))]
        if len(P) >= max(3, math.ceil((ylast - 2007) * 2 / 3)) and any(y <= 2010 for y, _ in P) and any(y >= ylast - 2 for y, _ in P):
            mx = sum(y for y, _ in P) / len(P); my = sum(v for _, v in P) / len(P)
            bb = sum((y - mx) * (v - my) for y, v in P) / sum((y - mx) ** 2 for y, _ in P)
            g[t] = {"pa": round(100 * (math.exp(bb) - 1), 1), "tot": round(100 * (math.exp(bb * (ylast - 2008)) - 1))}
    if g:
        m["g"] = g
    ph = d["photos"].get(b)
    if ph:
        ph = dict(ph)
        if os.path.exists(f"img/ph/{b}.jpg"):   # selbst gehostet (tools/fetch_photos.py), lädt zuverlässiger als Wikimedia-Hotlinks
            ph["src"] = f"img/ph/{b}.jpg"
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
            if r.get("r4s") == "U":   # BFS: geringe Zuverlässigkeit, Hinweis auf der Seite (rLow in index.html)
                out[b]["rent"]["r4u"] = 1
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
# überall gleich aus dem Preisniveau – log-lineare Regression der BFS-Mieten auf das Mittel der Wohnungsmediane der letzten drei
# Jahre (kein Nachbar-Ansatz, damit nicht zwei Methoden gemischt werden). Getrennt als m.rentE gespeichert, damit echte Werte nirgends
# mit Schätzungen vermischt werden. Kreuzvalidierung auf den BFS-Gemeinden (12.12.2026): im Mittel ~4 % Abweichung.
# Elastizität < 1: höheres Preisniveau → etwas höhere Miete, aber tiefere Mietrendite (kein Doppelzählen des Preisanstiegs).
import math
def _lvl(m):
    s = m.get("etw") or {}
    if not s:
        return None
    y = max(int(k) for k in s)
    v = [s.get(str(z)) for z in (y, y - 1, y - 2) if s.get(str(z))]
    return sum(v) / len(v) if len(v) >= 2 else None
known = [b for b, m in out.items() if (m.get("rent") or {}).get("r4") and _lvl(m)]
if len(known) >= 10:
    xs = [(math.log(_lvl(out[b])), math.log(out[b]["rent"]["r4"])) for b in known]
    mx, my = sum(x for x, _ in xs) / len(xs), sum(y for _, y in xs) / len(xs)
    slope = sum((x - mx) * (y - my) for x, y in xs) / sum((x - mx) ** 2 for x, _ in xs)
    n = 0
    for b, m in out.items():
        if (m.get("rent") or {}).get("r4") or not _lvl(m):
            continue
        m["rentE"] = {"r4": round(math.exp(my + slope * (math.log(_lvl(m)) - mx)), -1)}
        n += 1
    meta["rentE"] = {"n": len(xs), "slope": round(slope, 3)}
    print("rent estimates:", n)
# Preisindex IMPI (BFS, tools/fetch_impi.py) nach Gemeindetyp, damit Preise auf den neusten Stand indexiert gezeigt werden können
# (Entscheid Luca 12.12.2026). Nur für Preisniveaus und Tragbarkeit, nicht für die Rangliste. Typ aus features.json (BFS-Typologie 9):
# 11/12/13 → 1/2/3 (städtisch nach Agglomerationsgrösse), 2x → 4 (intermediär), 3x → 5 (ländlich).
try:
    ij = json.load(open("data/impi.json"))
    ft = json.load(open("data/features.json"))["byBfs"]
    for b, m in out.items():
        t9 = str((ft.get(b) or {}).get("type9") or "")
        if t9[:1] in ("1", "2", "3") and len(t9) == 2:
            m["it"] = int(t9[1]) if t9[0] == "1" else 4 if t9[0] == "2" else 5
    qs = list(ij["q"])
    yr = {}
    for k, v in ij["q"].items():
        y = k[3:]
        yr.setdefault(y, []).append(v)
    avg = lambda L, t: [round(sum(x[t][i] for x in L) / len(L), 3) for i in range(6)]
    last2 = [ij["q"][k] for k in qs[-2:]]   # Mittel der zwei neusten Quartale: glättet Ausschläge (Typ 3 hat nur 2 Zürcher Gemeinden)
    meta["impi"] = {"src": ij["src"], "url": ij["url"], "latest": ij["latest"], "types": ij["types"],
                    "now": {t: avg(last2, t) for t in ("efh", "egw")},
                    "yr": {y: {t: avg(L, t) for t in ("efh", "egw")} for y, L in yr.items() if len(L) == 4}}
    # Laufendes Jahr, noch unvollständig (z. B. Q1–Q3 2026): nur für die vorläufige Rangliste (Wunsch Luca 13.12.2026)
    yc = max(yr, key=int)
    if len(yr[yc]) < 4:
        meta["impi"]["ytd"] = {"y": yc, "n": len(yr[yc]), **{t: avg(yr[yc], t) for t in ("efh", "egw")}}
    mp = ij.get("mpi") or {}
    if mp:   # Mietpreisindex: Mittel der Monate der zwei neusten IMPI-Quartale (gleicher Stand wie die Preise) und Dezemberwerte je Jahr
        mons = [f"{k[3:]}-{(int(k[1]) - 1) * 3 + i:02d}" for k in qs[-2:] for i in (1, 2, 3)]
        mv = [mp[x] for x in mons if x in mp]
        meta["impi"]["rent"] = {"src": ij["mpi_src"], "now": round(sum(mv) / len(mv), 3),
                                "dec": {k[:4]: v for k, v in mp.items() if k.endswith("-12")}}
    print("impi", ij["latest"], "types", sum(1 for m in out.values() if m.get("it")))
except FileNotFoundError:
    print("no impi.json yet")
# Mietentwicklung Kanton Zürich (BFS-Strukturerhebung, 4 Zimmer, data/rents_canton.json): damit die Rangliste die Gemeindemiete
# (Stand 2023) auf das jeweilige Jahr zurückrechnet, statt für alle Jahre den Stand 2023 zu nehmen (Entscheid Luca 12.12.2026)
try:
    rc = json.load(open("data/rents_canton.json"))
    meta["rentIdx"] = {"src": rc.get("src"), "r4": {y: o["r4"] for y, o in rc["years"].items() if o.get("r4") and int(y) >= 2008}}
except FileNotFoundError:
    pass
json.dump({"meta": meta, "m": out, "shapes": shapes}, open("data/demo.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), "municipalities")
# Verlauf des Steuerfusses -> data/steuer_zh.json
import build_tax_hist
build_tax_hist.build("zh")
