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


CKAN_API = "https://ckan.opendata.swiss/api/3/action/"
DATASET_ID = "77@statistisches-amt-kanton-zuerich"   # Freihandverkäufe von Immobilien inkl. Medianpreisen (per municipality)
KINDS = (("efh", ("einfamilienh", "efh")), ("etw", ("stockwerk", "eigentumswohn", "stwe", "etw")))


def classify(txt):
    t = (txt or "").lower()
    for kind, keys in KINDS:
        if any(k in t for k in keys):
            return kind
    return None


def pick(cols, keys, exclude=()):
    for c in cols:
        lc = c.lower()
        if any(k in lc for k in keys) and not any(e in lc for e in exclude):
            return c
    return None


def num(v):
    try:
        return float(str(v).replace("'", "").replace("\u2019", "").strip())
    except ValueError:
        return None


def read_csv(raw):
    header = raw.split("\n", 1)[0]
    delim = max((",", ";", "\t"), key=header.count)   # robust: pick the most frequent separator
    return list(csv.DictReader(io.StringIO(raw), delimiter=delim))


def is_target(p):
    org = ((p.get("organization") or {}).get("name") or "").lower()
    title = text(p.get("title")).lower()
    urls = " ".join((r.get("url") or "") + " " + (r.get("download_url") or "") for r in p.get("resources", []))
    if "KTZH_00000077_" in urls:
        return True
    return ("zuerich" in org or "zurich" in org) and "freihandverk" in title and "median" in title


def find_dataset():
    queries = [
        {"fq": f'identifier:"{DATASET_ID}"'},
        {"q": "Freihandverkäufe Immobilien Medianpreisen", "fq": "organization:statistisches-amt-kanton-zuerich"},
        {"q": "Freihandverkäufe von Immobilien Medianpreisen"},
        {"q": "Freihandverkäufe Immobilien Kanton Zürich"},
    ]
    seen = set()
    for q in queries:
        q["rows"] = 50
        try:
            res = json.loads(get(CKAN_API + "package_search?" + urllib.parse.urlencode(q)))["result"]["results"]
        except Exception as e:
            print("query failed:", q, e)
            continue
        for p in res:
            if p.get("name") in seen:
                continue
            seen.add(p.get("name"))
            print("candidate:", p.get("name"), "|", text(p.get("title")),
                  "|", (p.get("organization") or {}).get("name"))
            if is_target(p):
                print("-> using dataset:", p.get("name"))
                return p
    sys.exit("Municipality price dataset (KTZH_00000077) not found - see candidates above")


def parse_prices(rows, label, fixed_kind):
    cols = [c for c in rows[0].keys() if c]
    print(f"[{label}] columns: {cols}")
    for r in rows[:3]:
        print(f"[{label}] row: {r}")
    c_year = pick(cols, ("jahr", "year"))
    c_bfs = pick(cols, ("bfs", "gemeinde_nr", "gemeindenr", "gemnr", "gde_nr", "gebiet_id", "gebietsnr"))
    c_name = pick(cols, ("gemeinde", "gebiet_name", "gebiet", "name"), exclude=("nr", "bfs", "_id"))
    c_val = next((c for c in cols if c.strip().lower() == "median"), None) or \
        pick(cols, ("median", "indikator_value", "wert", "value"), exclude=("anz", "q1", "q2", "q3", "q7", "q9"))
    c_kind = None
    if not fixed_kind:
        for c in cols:
            if c in (c_year, c_bfs, c_name, c_val):
                continue
            if any(classify(r.get(c)) for r in rows[:500]):
                c_kind = c
                break
    print(f"[{label}] using year={c_year} bfs={c_bfs} name={c_name} value={c_val} type={c_kind or fixed_kind}")
    if not (c_year and c_bfs and c_val and (c_kind or fixed_kind)):
        sys.exit(f"[{label}] could not identify the columns - see the rows above")
    prices, names = {}, {}
    for r in rows:
        kind = fixed_kind or classify(r.get(c_kind))
        bfs, val, yr = num(r.get(c_bfs)), num(r.get(c_val)), str(r.get(c_year, ""))[:4]
        if not kind or bfs is None or val is None or not yr.isdigit():
            continue
        bfs = int(bfs)
        if not 1 <= bfs <= 298:            # BFS numbers of Zurich municipalities
            continue
        prices.setdefault(kind, {}).setdefault(str(bfs), {})[yr] = round(val)
        if c_name and r.get(c_name):
            names[str(bfs)] = r[c_name].strip()
    for k, v in prices.items():
        print(f"[{label}] {k}: {len(v)} municipalities")
    return prices, names


def load_prices():
    pkg = find_dataset()
    out, names = {}, {}
    for res in pkg.get("resources", []):
        title = text(res.get("title")) or text(res.get("name"))
        url = res.get("download_url") or res.get("url") or ""
        fmt = (res.get("format") or "").upper()
        print(f"resource: {title!r} format={fmt} url={url}")
        if not (fmt == "CSV" or url.lower().endswith(".csv")):
            continue
        rows = read_csv(get(url))
        if not rows:
            continue
        p, n = parse_prices(rows, title[:40], classify(title))
        for k, v in p.items():
            if len(v) >= 50 and k not in out:
                out[k] = v
        names.update(n)
    if not out:
        sys.exit("No municipality-level prices found - see the resources and columns above")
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
                "prices": "Statistisches Amt des Kantons Zürich, Handänderungsstatistik (" + DATASET_ID + "), median sale prices",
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
