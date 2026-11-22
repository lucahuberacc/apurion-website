#!/usr/bin/env python3
"""Fetches official open data for the apurion Zurich price map and writes data/zh.json.

Sources
- Property prices: "Immobilienpreise im Kanton Zürich" (Statistisches Amt / Amt für Statistik
  und Daten Kanton Zürich), via the opendata.swiss CKAN API. Based on the cantonal
  Handänderungsstatistik (prices actually paid).
- Municipality boundaries: swisstopo swissBOUNDARIES3D via api3.geo.admin.ch (WGS84 GeoJSON).

Runs with the Python standard library only. Prints the detected CSV structure so a failed
run can be diagnosed from the GitHub Actions log.
"""
import csv, hashlib, io, json, math, os, sys, urllib.parse, urllib.request
from datetime import date

sys.setrecursionlimit(20000)

CKAN = "https://ckan.opendata.swiss/api/3/action/package_show?id="
DATASET = "immobilienpreise-im-kanton-zurich"
GEO = "https://api3.geo.admin.ch/rest/services/api/MapServer/identify"
LAYER = "ch.swisstopo.swissboundaries3d-gemeinde-flaeche.fill"
BBOX = (8.35, 47.15, 9.00, 47.70)          # covers the Canton of Zurich (lon/lat)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "zh.json")
UA = {"User-Agent": "apurion-data-bot/1.0"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
        return r.read().decode("utf-8-sig", errors="replace")


def text(v):
    if isinstance(v, dict):
        return v.get("de") or next((x for x in v.values() if x), "")
    return v or ""


def classify(title):
    t = title.lower()
    if "einfamilienh" in t:
        return "efh"
    if "eigentumswohn" in t or "stockwerk" in t:
        return "etw"
    return None


def pick(cols, keys, exclude=()):
    for c in cols:
        lc = c.lower()
        if any(k in lc for k in keys) and not any(e in lc for e in exclude):
            return c
    return None


def num(v):
    try:
        return float(str(v).replace("'", "").replace("’", "").strip())
    except ValueError:
        return None


def parse_prices(raw, label):
    try:
        dialect = csv.Sniffer().sniff(raw[:5000], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.DictReader(io.StringIO(raw), dialect=dialect))
    if not rows:
        sys.exit(f"{label}: CSV is empty")
    cols = list(rows[0].keys())
    print(f"[{label}] columns: {cols}")
    print(f"[{label}] first row: {rows[0]}")
    c_year = pick(cols, ("jahr", "year", "datum", "date"))
    c_bfs = pick(cols, ("bfs", "gebiet_id", "gemeinde_nr", "gemnr", "gde_nr"))
    c_name = pick(cols, ("gebiet_name", "gemeinde", "name"), exclude=("nr", "bfs", "_id"))
    c_val = pick(cols, ("median", "preis", "wert", "value"),
                 exclude=("anz", "anzahl", "q1", "q3", "quart", "einheit", "unit"))
    print(f"[{label}] using year={c_year} bfs={c_bfs} name={c_name} value={c_val}")
    if not (c_year and c_bfs and c_val):
        sys.exit(f"[{label}] could not identify the columns - adjust parse_prices()")
    prices, names = {}, {}
    for r in rows:
        bfs, val, yr = num(r.get(c_bfs)), num(r.get(c_val)), str(r.get(c_year, ""))[:4]
        if bfs is None or val is None or not yr.isdigit():
            continue
        bfs = int(bfs)
        if not 1 <= bfs <= 298:            # BFS numbers of Zurich municipalities
            continue
        prices.setdefault(str(bfs), {})[yr] = round(val)
        if c_name and r.get(c_name):
            names[str(bfs)] = r[c_name].strip()
    print(f"[{label}] municipalities with data: {len(prices)}")
    if len(prices) < 50:
        sys.exit(f"[{label}] too few municipalities - check the CSV structure above")
    return prices, names


def load_prices():
    pkg = json.loads(get(CKAN + DATASET))["result"]
    out, names = {}, {}
    for res in pkg.get("resources", []):
        title = text(res.get("title")) or text(res.get("name"))
        url = res.get("download_url") or res.get("url") or ""
        fmt = (res.get("format") or "").upper()
        print(f"resource: {title!r} format={fmt} url={url}")
        kind = classify(title)
        if kind and kind not in out and (fmt == "CSV" or url.lower().endswith(".csv")):
            out[kind], n = parse_prices(get(url), kind)
            names.update(n)
    if not out:
        sys.exit("No price CSV found in the dataset - resource titles may have changed")
    return out, names


def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = math.hypot(dx, dy) or 1e-12
    dmax, idx = 0.0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / norm
        if d > dmax:
            dmax, idx = d, i
    if dmax > eps:
        return rdp(pts[:idx + 1], eps)[:-1] + rdp(pts[idx:], eps)
    return [pts[0], pts[-1]]


def simplify_ring(ring, eps=0.0004):        # ~30-40 m, plenty for a municipality map
    if len(ring) < 8:
        return ring
    mid = len(ring) // 2
    s = rdp(ring[:mid + 1], eps)[:-1] + rdp(ring[mid:], eps)
    s = [[round(x, 5), round(y, 5)] for x, y in s]
    return s if len(s) >= 4 else ring


def simplify(geom):
    if geom["type"] == "Polygon":
        geom["coordinates"] = [simplify_ring(r) for r in geom["coordinates"]]
    elif geom["type"] == "MultiPolygon":
        geom["coordinates"] = [[simplify_ring(r) for r in p] for p in geom["coordinates"]]
    return geom


def load_boundaries():
    feats = {}
    for page in range(40):
        q = {"geometryType": "esriGeometryEnvelope", "geometry": ",".join(map(str, BBOX)),
             "imageDisplay": "1000,1000,96", "mapExtent": ",".join(map(str, BBOX)),
             "tolerance": "0", "layers": f"all:{LAYER}", "sr": "4326",
             "returnGeometry": "true", "geometryFormat": "geojson", "offset": str(page * 50)}
        results = json.loads(get(GEO + "?" + urllib.parse.urlencode(q))).get("results", [])
        if page == 0 and results:
            print("boundary sample properties:", results[0].get("properties"))
        if not results:
            break
        for f in results:
            p = f.get("properties") or {}
            raw = f.get("id") or f.get("featureId") or p.get("bfs_nummer") or p.get("id")
            try:
                bfs = int(str(raw).split("_")[0])
            except ValueError:
                continue
            if 1 <= bfs <= 298 and str(bfs) not in feats and f.get("geometry"):
                feats[str(bfs)] = {"type": "Feature", "id": str(bfs),
                                   "properties": {"name": p.get("gemname") or p.get("label") or ""},
                                   "geometry": simplify(f["geometry"])}
    print(f"boundaries: {len(feats)} municipalities")
    if len(feats) < 100:
        sys.exit("Too few boundaries returned - check the geo.admin.ch request")
    return feats


def main():
    prices, names = load_prices()
    feats = load_boundaries()
    for bfs, f in feats.items():
        f["properties"]["name"] = names.get(bfs) or f["properties"]["name"]
    data = {"source": {
                "prices": "Statistisches Amt des Kantons Zürich, Handänderungsstatistik (opendata.swiss: "
                          + DATASET + "), median sale prices",
                "boundaries": "swisstopo swissBOUNDARIES3D via api3.geo.admin.ch"},
            "prices": prices,
            "geo": {"type": "FeatureCollection", "features": list(feats.values())}}
    body = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(body.encode()).hexdigest()
    try:
        with open(OUT, encoding="utf-8") as fh:
            if json.load(fh).get("hash") == digest:
                print("Data unchanged - nothing to do")
                return
    except (FileNotFoundError, ValueError):
        pass
    data.update(hash=digest, updated=date.today().isoformat())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"Wrote {OUT} ({os.path.getsize(OUT) // 1024} KB)")


if __name__ == "__main__":
    main()
