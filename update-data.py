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
KINDS = (("efh", ("einfamilienh", "efh")), ("etw", ("stockwerk", "eigentumswohn", "stwe", "etw")), ("land", ("bauland", "wohnbauland")))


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


DATASET = "immobilienpreise-im-kanton-zurich"   # Amt für Statistik und Daten Kanton Zürich (KTZH_00003158)


def parse_prices(rows, label, kind_hint):
    cols = [c for c in rows[0].keys() if c]
    print(f"  columns: {cols}")
    print(f"  first row: {rows[0]}")
    c_year = pick(cols, ("jahr", "year"))
    c_bfs = pick(cols, ("geolevelnumber", "bfs", "gemeinde_nr", "gemeindenr", "gem_nr", "gemnr", "gde_nr", "gebiet_id", "gebietsnr"))
    c_name = pick(cols, ("geolevelname", "gemeinde", "gebiet_name", "gebiet", "name"), exclude=("nr", "bfs", "_id"))
    c_val = next((c for c in cols if c.strip().lower() == "median"), None) or \
        pick(cols, ("median", "indikator_value", "wert", "value"), exclude=("anz", "q1", "q2", "q3", "q7", "q9"))
    c_kind = None
    if not kind_hint:
        for c in cols:
            if c not in (c_year, c_bfs, c_name, c_val) and any(classify(str(r.get(c))) for r in rows[:500]):
                c_kind = c
                break
    print(f"  using year={c_year} bfs={c_bfs} name={c_name} value={c_val} type={c_kind or kind_hint}")
    if not (c_year and c_bfs and c_val and (c_kind or kind_hint)):
        print("  -> skipped (not municipality-level prices)")
        return {}, {}
    prices, names = {}, {}
    for r in rows:
        kind = kind_hint or classify(str(r.get(c_kind)))
        bfs, val, yr = num(r.get(c_bfs)), num(r.get(c_val)), str(r.get(c_year, ""))[:4]
        if not kind or bfs is None or val is None or not yr.isdigit():
            continue
        if "pooling" in r and num(r["pooling"]) not in (None, 1):          # keep single-year values only
            continue
        if "geoLevelLevel" in r and num(r["geoLevelLevel"]) not in (None, 3):  # 3 = municipality
            continue
        bfs = int(bfs)
        if not 1 <= bfs <= 298:            # BFS numbers of Zurich municipalities
            continue
        prices.setdefault(kind, {}).setdefault(str(bfs), {})[yr] = round(val)
        if c_name and r.get(c_name):
            names[str(bfs)] = str(r[c_name]).strip()
    for k, v in prices.items():
        print(f"  -> {k}: {len(v)} municipalities")
    return prices, names


def json_rows(raw):
    d = json.loads(raw)
    if isinstance(d, dict):
        d = next((v for v in d.values() if isinstance(v, list)), [])
    return [r for r in d if isinstance(r, dict)]


def load_prices():
    pkg = json.loads(get(CKAN_API + "package_show?id=" + DATASET))["result"]
    out, names = {}, {}
    for res in pkg.get("resources", []):
        title = text(res.get("title")) or text(res.get("name"))
        url = res.get("download_url") or res.get("url") or ""
        fmt = (res.get("format") or "").upper()
        print(f"resource: {title!r} format={fmt} url={url}")
        try:
            if fmt == "CSV" or url.lower().endswith(".csv"):
                rows = read_csv(get(url))
            elif fmt == "JSON" or url.lower().endswith(".json"):
                rows = json_rows(get(url))
            else:
                print("  -> skipped (format)")
                continue
        except Exception as e:
            print("  -> could not read:", e)
            continue
        if not rows:
            print("  -> empty")
            continue
        p, n = parse_prices(rows, title, classify(title))
        for k, v in p.items():
            if len(v) >= 50 and k not in out:
                out[k] = v
        names.update(n)
    print("price types found:", {k: len(v) for k, v in out.items()})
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


def fetch_boundaries(year=None):
    """All ZH municipality polygons from the identify API; with year, only that year's version."""
    best = {}                                 # bfs -> (jahr, feature)
    for page in range(300):
        q = {"geometryType": "esriGeometryEnvelope", "geometry": ",".join(map(str, BBOX)),
             "imageDisplay": "1000,1000,96", "mapExtent": ",".join(map(str, BBOX)),
             "tolerance": "0", "layers": f"all:{LAYER}", "sr": "4326",
             "returnGeometry": "true", "geometryFormat": "geojson", "offset": str(page * 50)}
        if year:
            q["timeInstant"] = str(year)
        results = json.loads(get(GEO + "?" + urllib.parse.urlencode(q))).get("results", [])
        if not results:
            break
        if page == 0:
            print("  sample:", json.dumps({k: v for k, v in (results[0].get("properties") or {}).items()}, ensure_ascii=False)[:600])
        for f in results:
            p = f.get("properties") or {}
            if p.get("kanton") and p.get("kanton") != "ZH":
                continue
            if p.get("objektart_lookup") and p.get("objektart_lookup") != "politische_gemeinde":
                continue
            bfs = num(p.get("gde_nr") or p.get("bfs_nummer"))
            if bfs is None or not 1 <= bfs <= 298 or not f.get("geometry"):
                continue
            jahr = num(p.get("jahr")) or 0
            bfs = str(int(bfs))
            if bfs not in best or jahr > best[bfs][0]:
                best[bfs] = (jahr, f)
    print(f"boundaries year={year or 'all'}: pages read {page}, municipalities {len(best)}")
    return best


def load_boundaries():
    # Request only the current version: without a time filter the layer returns every
    # historical version back to 1850, and current ones (e.g. Zurich 261, Winterthur 230,
    # merged municipalities) got lost. Try the newest years first.
    best = {}
    for year in range(date.today().year, date.today().year - 4, -1):
        best = fetch_boundaries(year)
        if len(best) >= 150:
            break
    else:
        sys.exit("No complete current boundary set found - check the geo.admin.ch request")
    feats = {}
    for bfs, (_, f) in best.items():
        p = f.get("properties") or {}
        feats[bfs] = {"type": "Feature", "id": bfs,
                      "properties": {"name": p.get("gemname") or p.get("label") or ""},
                      "geometry": simplify(f["geometry"])}
    return feats


def main():
    prices, names = load_prices()
    feats = load_boundaries()
    latest = {bfs for kind in prices.values() for bfs, s in kind.items() if s and max(map(int, s)) >= date.today().year - 3}
    missing = sorted(latest - set(feats), key=int)
    print(f"municipalities with recent prices but no boundary: {missing or 'none'}")
    for bfs, f in feats.items():
        f["properties"]["name"] = names.get(bfs) or f["properties"]["name"]
    data = {"source": {
                "prices": "Amt für Statistik und Daten Kanton Zürich, Handänderungsstatistik (opendata.swiss: " + DATASET + "), median prices",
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
