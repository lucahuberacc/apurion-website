#!/usr/bin/env python3
"""Aargau for the start page app (index.html), same shape as data/demo.json so that search, map, municipality page and
favourites work with the same code. -> data/demo_ag.json {"meta", "m", "shapes"}

Official: tax multipliers (canton, data/ag_tax.json), 4-room rents of 13 towns (BFS, data/rents_ag.json), travel times
(timetable data/ag_work_pt.json and data/city_pt.json, OpenStreetMap data/car_times.json). Estimated: all prices and the other rents (ag_model.py).
Every estimate carries a flag: m.pe = 1 with ranges in m.rg, m.rent.e = 1. Fields without data stay away: growth, price
history, share of Matura. Indices (rents to today) come from demo.json at runtime. No network."""
import json, os

import build_tax_hist
from city_pt import candidates

HERE = os.path.dirname(os.path.abspath(__file__))
D = lambda f: json.load(open(os.path.join(HERE, "data", f)))
CAR = {"win": "Winterthur", "apt": "Zürich Flughafen", "zug": "Zug", "bad": "Baden", "aar": "Aarau", "bas": "Basel", "luz": "Luzern",
       "olt": "Olten"}                                           # only for the nearest city by car, no destination of the search (not in meta.work.dest)
HOME = {"aar": "4001", "bad": "4021"}
NEAR = ("hb", "win", "zug", "bad", "aar", "bas", "luz")           # cities for "connections per hour to the nearest city", plus city_pt.py
HB = (8.5402, 47.3782)


def main():
    est, can, tax, rents = D("ag_estimates.json"), D("cantons.json")["c"]["ag"], D("ag_tax.json"), D("rents_ag.json")
    pt, car, demo, geo = D("ag_work_pt.json"), D("car_times.json"), D("demo.json")["meta"], D("ag.json")["geo"]["features"]
    try:
        photos = D("ag_photos.json")
    except FileNotFoundError:
        photos = {}
    out, city = {}, candidates(os.path.join(HERE, "data", "city_pt.json"))
    for b, n in can["names"].items():
        e, c = est["est"].get(b) or {}, car.get(b) or {}
        m = {"n": n, "pe": 1, "rg": {}}
        for t in ("etw", "efh"):
            if e.get(t):
                m[t] = {est["model"]["ref"]: e[t][0]}
                m["rg"][t] = e[t][1:]
        if tax["m"].get(b) is not None:
            m["tax"] = tax["m"][b]
        T = lambda k: (pt["t"].get(k) or {}).get(b) or {}
        if T("hb").get("min") is not None:
            m["pt"] = {"min": T("hb")["min"], "ph": T("hb").get("ph"), "stop": pt["s"][b][1], "tr": T("hb").get("tr")}
        if c.get("Zürich HB") is not None:
            m["car"] = c["Zürich HB"]
        w = {}
        for k, name in CAR.items():
            p, a = T(k).get("min"), 0 if HOME.get(k) == b else c.get(name)
            if p is not None or a is not None:
                w[k] = [p, a]
        if w:
            m["w"] = w
        near = [(T(k)["min"], i, k, T(k)["ph"]) for i, k in enumerate(NEAR) if T(k).get("min") and T(k).get("ph") is not None]
        near += [(v[b]["min"], i, k, v[b]["ph"]) for i, (k, v) in enumerate(city.items(), 9) if b in v]
        if near:
            x = min(near)
            m["nc"] = [x[2], x[0], x[3]]
        r = rents["m"].get(b) or {}
        if r.get("r4"):
            m["rent"] = {"r4": r["r4"], **({"r4u": 1} if r.get("r4s") == "U" else {})}
        elif e.get("r4"):
            m["rent"] = {"r4": e["r4"], "e": 1}
        if e.get("m2"):
            m["m2"] = {"v": {est["model"]["ref"]: e["m2"]}, "k": "mod", "s": e["s"]}
        fx = can["fx"].get(b) or {}
        for k in ("land", "inc"):                                      # building land (estimate) and median taxable income (ESTV)
            if fx.get(k):
                m[k] = fx[k]
        ph = photos.get(b)
        if ph and os.path.exists(os.path.join(HERE, "img", "ph", b + ".jpg")):
            m["ph"] = {**ph, "src": f"img/ph/{b}.jpg"}
        out[b] = m
    # same projection as build_cantons.py: fit it from the outlines instead of repeating the code
    lon = [q[0] for f in geo for q in points(f["geometry"])]
    lat = [q[1] for f in geo for q in points(f["geometry"])]
    x0, x1, y0, y1 = min(lon), max(lon), min(lat), max(lat)
    pos = lambda p: [round((p[0] - x0) / (x1 - x0) * can["w"], 1), round((y1 - p[1]) / (y1 - y0) * can["h"], 1)]
    mo = est["model"]
    meta = {"canton": "ag", "updated": est["generated"], "asOf": est["asOf"], "taxYear": tax["year"],
            "transit": {"date": pt["meta"]["date"], "dates": pt["meta"]["dates"], "window": pt["meta"]["window"], "to": "Zürich HB"},
            "work": {"date": pt["meta"]["date"], "dates": pt["meta"]["dates"], "window": pt["meta"]["window"],
                     "dest": {k: v for k, v in pt["meta"]["dest"].items() if k != "hb"}},
            "src": {"tax": "Kanton Aargau, Departement Volkswirtschaft und Inneres: Steuerfuss der Einwohnergemeinde, natürliche Personen, ohne Kirchensteuer",
                    "taxUrl": tax["url"], "transit": demo["src"]["transit"], "car": "OpenStreetMap-Routing (FOSSGIS), Fahrzeit ohne Verkehr ab dem Zentrum der Gemeinde zu den erfassten Zielorten; nächste Stadt ist die schnellste davon",  # AG: nearest city by car = fastest of the listed destinations, not only Zürich HB (PR 288)
                    "photos": demo["src"]["photos"]},
            "map": {"w": can["w"], "h": can["h"], "km": round((y1 - y0) * 111.2 / can["h"], 5), "off": pos(HB)},
            "rent": {"src": demo["rent"]["src"], "url": demo["rent"]["url"], "period": rents["period"], "n": len(rents["m"]),
                     "err": round(100 * mo["rent"]["looAg"])},
            "model": {"etw": round(100 * mo["etw_m2"]["looSd"]), "efh": round(100 * mo["efh"]["looSd"]), "bl": round(100 * abs(mo["blRatio"] - 1))}}
    assert meta["rent"]["period"] == demo["rent"]["period"], "rents of both cantons must have the same date (index in rIx)"
    json.dump({"meta": meta, "m": out, "shapes": can["shapes"]}, open(os.path.join(HERE, "data", "demo_ag.json"), "w"),
              ensure_ascii=False, separators=(",", ":"))
    print(len(out), {k: sum(1 for m in out.values() if m.get(k)) for k in ("etw", "efh", "tax", "pt", "car", "w", "nc", "rent", "m2", "ph")})
    build_tax_hist.build("ag")                                         # Verlauf des Steuerfusses -> data/steuer_ag.json


def points(g):
    for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
        yield from poly[0]


if __name__ == "__main__":
    main()
