"""Start page: one map per canton (besides Zürich), for the swipe view.

Reads only files already in the repo (data/ag.json, data/ext.json, data/zh.json, data/features_ch.json) and writes
  data/cantons.json  simplified municipality outlines in SVG coordinates (width 1000, like the Zürich map in demo.json),
                     one value per municipality (and year) for the canton's main figure, and a few facts per municipality
                     for the municipality page;
  data/labels.json   the three largest municipalities per canton (by number of dwellings, GWR via features_ch.json)
                     with a label point, also for Zürich (same projection as demo.json). Small, loaded with the start page.

Each canton keeps its own measure and source; they are NOT the same figure:
  ag  apartment median price, apurion model estimate (not validated against measured Aargau prices)
  bl  average price of residential building land per m2 (Statistisches Amt BL)
  ge  published median price per m2 of apartments (OCSTAT)
  tg  assessed land price, single-family-house zones, per m2 (Kanton Thurgau)
"""
import json, math

ag = json.load(open("data/ag.json"))
ext = json.load(open("data/ext.json"))
zh = json.load(open("data/zh.json"))
fch = json.load(open("data/features_ch.json"))["byBfs"]
# Genève is not in features_ch.json (no GWR extract yet). Largest municipalities by population (BFS STATPOP):
# Genève, Vernier, Lancy. Stable order for many years; replace with GWR dwellings once Genève is in features_ch.json.
GE_BIG = ["6621", "6643", "6628"]


def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [poly[0] for poly in polys]


def ring_area_centroid(r):
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1]):
        f = x0 * y1 - x1 * y0
        a += f; cx += (x0 + x1) * f; cy += (y0 + y1) * f
    if abs(a) < 1e-12:
        return 0.0, sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r)
    return abs(a) / 2, cx / (3 * a), cy / (3 * a)


def label_point(f, pt):
    """Centroid of the largest ring, in SVG coordinates."""
    best = max((ring_area_centroid(r) for r in rings(f["geometry"])), key=lambda t: t[0])
    x, y = pt((best[1], best[2]))
    return [round(x), round(y)]


def projection(feats, nd=0):
    pts = [c for f in feats for r in rings(f["geometry"]) for c in r]
    lons, lats = [c[0] for c in pts], [c[1] for c in pts]
    k = math.cos(math.radians(sum(lats) / len(lats)))
    sx = 1000 / ((max(lons) - min(lons)) * k)
    return lambda c: (round((c[0] - min(lons)) * k * sx, nd), round((max(lats) - c[1]) * sx, nd))


def biggest(feats, ids, pt):
    by = {str(f["id"]): f for f in feats}
    return [{"b": b, "n": by[b]["properties"]["name"] if "name" in by[b]["properties"] else fch.get(b, {}).get("name", b), "p": label_point(by[b], pt)} for b in ids if b in by]


def top3(feats):
    ids = [str(f["id"]) for f in feats if fch.get(str(f["id"]), {}).get("dwellings")]
    return sorted(ids, key=lambda b: -fch[b]["dwellings"])[:3]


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
# facts for the municipality page (from ag.json, already shown in the app popup)
fx = {}
for f in feats:
    i = ag["info"].get(f["id"]) or ag["info"].get(str(f["id"])) or {}
    d = {k: i[k] for k in ("efh", "zh", "zhph", "pt", "centre", "inc", "land") if i.get(k) is not None}
    if d:
        fx[str(f["id"])] = d
labels = {}
pt = projection(feats)
labels["ag"] = biggest(feats, top3(feats), pt)
out["c"]["ag"] = {
    "name": "Aargau", "unit": "chf", "est": True, "years": None, "w": W, "h": H, "shapes": shapes,
    "names": {str(f["id"]): f["properties"]["name"] for f in feats}, "v": v, "rng": rng, "fx": fx,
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
    # Genève also publishes the median sale price of houses: shown on the municipality page
    if kt == "ge":
        out["c"][kt]["efh"] = {str(f["id"]): {y: x for y, x in sorted(ext["s"][str(f["id"])]["efh"].items()) if int(y) >= y0}
                               for f in feats if ext["s"].get(str(f["id"]), {}).get("efh")}
        out["c"][kt]["efh_grp"] = {str(f["id"]): {y: x for y, x in ext["s"][str(f["id"])]["grp_efh"].items() if int(y) >= y0}
                                   for f in feats if ext["s"].get(str(f["id"]), {}).get("grp_efh")}
    # facts for the municipality page (GWR, BFS, ESTV via features_ch.json)
    fx = {}
    for f in feats:
        i = fch.get(str(f["id"]))
        if i:
            d = {k: i[k] for k in ("dwellings", "ptMin", "centre", "incMed", "medYear") if i.get(k) is not None}
            if d:
                fx[str(f["id"])] = d
    if fx:
        out["c"][kt]["fx"] = fx
    pt = projection(feats)
    labels[kt] = biggest(feats, GE_BIG if kt == "ge" else top3(feats), pt)

# Zürich: same projection and rounding as build_demo.py, so the labels sit on the existing start-page map
zf = zh["geo"]["features"]
labels["zh"] = biggest(zf, top3(zf), projection(zf, 1))
json.dump(labels, open("data/labels.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("labels", {k: [x["n"] for x in v] for k, v in labels.items()})

json.dump(out, open("data/cantons.json", "w"), ensure_ascii=False, separators=(",", ":"))
for k, c in out["c"].items():
    print(k, c["name"], len(c["shapes"]), "shapes", len(c["v"]), "with value", c["years"])
