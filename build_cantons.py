"""Start page: one map per canton (besides Zürich), for the swipe view.

Reads only files already in the repo (data/ag.json, data/ext.json) and writes data/cantons.json:
simplified municipality outlines in SVG coordinates (width 1000, like the Zürich map in demo.json)
plus one value per municipality (and year) for the canton's main figure.

Each canton keeps its own measure and source; they are NOT the same figure:
  ag  apartment median price, apurion model estimate (not validated against measured Aargau prices)
  bl  average price of residential building land per m2 (Statistisches Amt BL)
  ge  published median price per m2 of apartments (OCSTAT)
  tg  assessed land price, single-family-house zones, per m2 (Kanton Thurgau)
"""
import json, math

ag = json.load(open("data/ag.json"))
ext = json.load(open("data/ext.json"))


def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [poly[0] for poly in polys]


def outline(feats):
    """Simplified SVG paths, same projection as the Zürich map (build_demo.py), slightly coarser to keep the file small."""
    pts = [c for f in feats for r in rings(f["geometry"]) for c in r]
    lons, lats = [c[0] for c in pts], [c[1] for c in pts]
    k = math.cos(math.radians(sum(lats) / len(lats)))
    W = 1000
    sx = W / ((max(lons) - min(lons)) * k)
    H = round((max(lats) - min(lats)) * sx)
    pt = lambda c: (round((c[0] - min(lons)) * k * sx), round((max(lats) - c[1]) * sx))
    shapes = {}
    for f in feats:
        parts = []
        for r in rings(f["geometry"]):
            ring = [pt(c) for c in r]
            keep = [ring[0]]
            for q in ring[1:]:
                if abs(q[0] - keep[-1][0]) + abs(q[1] - keep[-1][1]) >= 3:
                    keep.append(q)
            if len(keep) >= 4:
                parts.append("M" + "L".join(f"{x:g},{y:g}" for x, y in keep) + "Z")
        if parts:
            shapes[str(f["id"])] = "".join(parts)
    return W, H, shapes


out = {"order": ["ag", "bl", "ge", "tg"], "c": {}}

# Aargau: model estimate, one snapshot, with the model range
feats = ag["geo"]["features"]
W, H, shapes = outline(feats)
v, rng = {}, {}
for f in feats:
    i = ag["info"].get(f["id"]) or ag["info"].get(str(f["id"])) or {}
    if i.get("etw"):
        v[str(f["id"])] = i["etw"][0]
        rng[str(f["id"])] = i["etw"][1:3]
out["c"]["ag"] = {
    "name": "Aargau", "unit": "chf", "est": True, "years": None, "w": W, "h": H, "shapes": shapes,
    "names": {str(f["id"]): f["properties"]["name"] for f in feats}, "v": v, "rng": rng,
    "updated": ag.get("updated"),
}

# Basel-Landschaft, Genève, Thurgau: published figures per year
KEY = {"bl": "land", "ge": "m2", "tg": "land"}
for kt in ("bl", "ge", "tg"):
    feats = [f for f in ext["geo"]["features"] if f["properties"]["kt"] == kt]
    W, H, shapes = outline(feats)
    key = KEY[kt]
    v, grp = {}, {}
    for f in feats:
        s = ext["s"].get(str(f["id"])) or ext["s"].get(f["id"]) or {}
        if s.get(key):
            v[str(f["id"])] = {y: s[key][y] for y in sorted(s[key])}
        g = s.get("grp_" + key)
        if g:
            grp[str(f["id"])] = g
    years = sorted({int(y) for d in v.values() for y in d})
    # slider from the first year with at least half of the best year's coverage
    cov = {y: sum(1 for d in v.values() if str(y) in d) for y in years}
    best = max(cov.values())
    y0 = max(2008, min(y for y in years if cov[y] >= best / 2))  # same start as the Zürich map
    v = {b: {y: x for y, x in d.items() if int(y) >= y0} for b, d in v.items()}
    grp = {b: {y: x for y, x in d.items() if int(y) >= y0} for b, d in grp.items()}
    c = ext["cantons"][kt]
    out["c"][kt] = {
        "name": c["name"], "unit": "m2", "est": False, "years": [y0, max(years)], "w": W, "h": H, "shapes": shapes,
        "names": {str(f["id"]): f["properties"]["name"] for f in feats}, "v": v, "src": c["src"], "url": c["url"],
    }
    if grp:
        out["c"][kt]["grp"] = grp

json.dump(out, open("data/cantons.json", "w"), ensure_ascii=False, separators=(",", ":"))
for k, c in out["c"].items():
    print(k, c["name"], len(c["shapes"]), "shapes", len(c["v"]), "with value", c["years"])
