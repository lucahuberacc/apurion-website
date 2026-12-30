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
import csv, hashlib, io, json, math, os, re, ssl, sys, time, urllib.parse, urllib.request
from datetime import date
from commute_all import transit_days

sys.setrecursionlimit(20000)

GEO = "https://api3.geo.admin.ch/rest/services/api/MapServer/identify"
LAYER = "ch.swisstopo.swissboundaries3d-gemeinde-flaeche.fill"
BBOX = (8.35, 47.15, 9.00, 47.70)          # covers the Canton of Zurich (lon/lat)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "zh.json")
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}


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
        for f in results:
            p = f.get("properties") or {}
            if p.get("kanton") and p.get("kanton") != "ZH":
                continue
            # current records are "gemeindegebiet", older ones "politische_gemeinde"
            if p.get("objektart_lookup") not in (None, "", "gemeindegebiet", "politische_gemeinde"):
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


# ---------------------------------------------------------------- municipal tax rates
TAX_CSV = "https://www.web.statistik.zh.ch/ogd/data/steuerfuesse/kanton_zuerich_stf_timeseries.csv"
# www.web.statistik.zh.ch does not send its intermediate certificate. Fetch it from DigiCert
# (the URL in the server certificate's AIA field) and verify normally against the system roots.
ZH_INTERMEDIATE = "http://cacerts.digicert.com/DigiCertG5TLSRSA4096SHA3842021CA1-1.crt"


def zh_context():
    ctx = ssl.create_default_context()
    der = urllib.request.urlopen(urllib.request.Request(ZH_INTERMEDIATE, headers=UA), timeout=30).read()
    ctx.load_verify_locations(cadata=ssl.DER_cert_to_PEM_cert(der))
    return ctx


def load_taxes(valid):
    """Municipal tax rate (Steuerfuss, % of the simple state tax, excl. church) per year."""
    with urllib.request.urlopen(urllib.request.Request(TAX_CSV, headers=UA), timeout=120, context=zh_context()) as r:
        rows = read_csv(r.read().decode("utf-8-sig", errors="replace"))
    tax = {}
    for r in rows:
        bfs, yr, val = num(r.get("BFSNR")), str(r.get("YEAR", ""))[:4], num(r.get("STF_O_KIRCHE1"))
        if bfs is None or not yr.isdigit() or not val:
            continue
        bfs = str(int(bfs))
        if bfs in valid:
            tax.setdefault(bfs, {})[yr] = round(val, 2)
    latest = max((y for s in tax.values() for y in s), default=None)
    print(f"taxes: {len(tax)} municipalities, latest year {latest}, Adliswil {tax.get('131', {}).get(latest)}")
    if len(tax) < 150:
        raise RuntimeError("too few municipalities with tax rates")
    return tax


# ---------------------------------------------------------------- income / tax capacity (Gemeindeporträt)
PORTRAIT = {
    "income": "https://www.web.statistik.zh.ch/ogd/data/KANTON_ZUERICH_316.csv",     # median taxable income, natural persons [CHF]
    "taxcap": "https://www.web.statistik.zh.ch/ogd/data/KANTON_ZUERICH_378.csv",     # tax capacity per inhabitant [CHF]
}


def load_portrait(url, valid):
    """Gemeindeporträt indicator CSV -> {bfs: {year: value}}. Columns are detected by name."""
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120, context=zh_context()) as r:
        rows = read_csv(r.read().decode("utf-8-sig", errors="replace"))
    if not rows:
        raise RuntimeError("empty CSV")
    cols = list(rows[0].keys())
    pick = lambda *keys: next((c for c in cols if any(k in c.upper() for k in keys)), None)
    c_bfs, c_year, c_val = pick("BFS"), pick("JAHR", "YEAR"), pick("VALUE", "WERT")
    print(f"  {url.rsplit('/', 1)[1]}: columns {cols}; using {c_bfs}, {c_year}, {c_val}")
    out = {}
    for r in rows:
        bfs, yr, val = num(r.get(c_bfs)), str(r.get(c_year, ""))[:4], num(r.get(c_val))
        if bfs is None or not yr.isdigit() or not val:
            continue
        bfs = str(int(bfs))
        if bfs in valid:
            out.setdefault(bfs, {})[yr] = round(val)
    latest = max((y for s in out.values() for y in s), default=None)
    print(f"  -> {len(out)} municipalities, years up to {latest}, Adliswil {out.get('131', {}).get(latest)}")
    if len(out) < 150:
        raise RuntimeError("too few municipalities")
    return out


# ---------------------------------------------------------------- public transport to Zurich HB
TRANSPORT = "https://transport.opendata.ch/v1/connections"
HB, HB_BFS = "Zürich HB", "261"


def minutes(dur):                         # "00d00:31:00" -> 31
    d, hms = dur.split("d")
    h, m, _ = hms.split(":")
    return int(d) * 1440 + int(h) * 60 + int(m)


def inside(lon, lat, geom):
    """Ray casting point-in-polygon for GeoJSON Polygon/MultiPolygon (outer rings only)."""
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    for poly in polys:
        ring, hit = poly[0], False
        for i in range(len(ring)):
            (x1, y1), (x2, y2) = ring[i - 1], ring[i]
            if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1 + 1e-15) + x1:
                hit = not hit
        if hit:
            return True
    return False


def fetch_json(url):
    for attempt in range(3):
        try:
            return json.loads(get(url))
        except Exception as e:
            print(f"  attempt {attempt + 1} failed for {url[:90]}: {e}")
            time.sleep(5 * (attempt + 1))
    return None


def origin_stop(names, geom):
    """Pick the departure stop: a station inside the municipality, preferring train stations."""
    cands, seen = [], set()
    for q in names:
        d = fetch_json("https://transport.opendata.ch/v1/locations?" + urllib.parse.urlencode({"query": q, "type": "station"})) or {}
        for st in d.get("stations") or []:
            c = st.get("coordinate") or {}
            x, y = c.get("x"), c.get("y")
            if not st.get("id") or st["id"] in seen or x is None or y is None:
                continue
            seen.add(st["id"])
            lat, lon = (x, y) if x > y else (y, x)      # API returns x = latitude
            if inside(lon, lat, geom):
                cands.append(st)
        time.sleep(0.2)
    if not cands:
        return None
    train = [st for st in cands if st.get("icon") == "train"]
    return (train or cands)[0]


# Timetable categories that count as rail (S-Bahn, regional, long-distance, international).
RAIL = {"S", "SN", "R", "RE", "IR", "IRE", "IC", "ICE", "EC", "EN", "EXT", "TGV", "RJ", "RJX", "PE", "NJ", "ICN", "D", "TER"}


def is_rail(cat, number):
    # The Forchbahn (S18 Zürich Stadelhofen - Esslingen) is listed as tram "T 18" in the timetable.
    return cat in RAIL or (cat == "T" and number.lstrip("0") == "18")


def parse_connection(c):
    """Departure time, duration, changes and whether the first ride is a train."""
    legs = []
    for sec in c.get("sections") or []:
        j = sec.get("journey")
        if not j:
            continue                                  # walking leg
        t0 = ((sec.get("departure") or {}).get("departureTimestamp")) or 0
        t1 = ((sec.get("arrival") or {}).get("arrivalTimestamp")) or 0
        legs.append(((j.get("category") or "").upper(), str(j.get("number") or ""), max(0, t1 - t0)))
    # A connection counts as a train connection only if the first ride is a train (walking to
    # the station is fine). Feeder buses to another town's station don't count.
    return {"dep": c["from"]["departure"][11:16], "min": minutes(c["duration"]),
            "transfers": c.get("transfers") or 0, "rail": bool(legs) and is_rail(legs[0][0], legs[0][1]),
            "legs": len(legs), "cats": {l[0] for l in legs}}


def load_transit(feats, names, previous=None, previous_date=None):
    """Fastest trip and number of departures to Zurich HB, weekday 07:00-07:59, from each municipality."""
    # Two Tuesdays two weeks apart; per municipality the faster one counts. This keeps temporary
    # closures out of the data (e.g. Zürich HB SZU, closed until the Dec 2026 timetable change: S4/S10
    # ended at Selnau, which made Adliswil and Langnau look ~13 min further from HB than normal).
    # Same days as work_pt.py (transit_days: no holiday timetable, one timetable year). Each value keeps its day ("day");
    # without an answer the previous value stays with its old day.
    days = [d.isoformat() for d in transit_days(date.today())]
    day = days[0]
    out, failed, kept, cats = {}, [], [], set()

    def keep(bfs, name):
        failed.append(name)
        if (previous or {}).get(bfs):
            out[bfs] = {"day": previous_date, **previous[bfs]}
            kept.append(f"{name} ({out[bfs]['day']})")
    for bfs in sorted(feats, key=int):
        if bfs == HB_BFS:
            continue
        base = [n for n in dict.fromkeys([names.get(bfs), feats[bfs]["properties"].get("sname")]) if n]
        queries = [re.sub(r"\s*\((\w+)\)", r" \1", n) for n in base]
        queries += [q + " ZH" for q in queries if not q.endswith(" ZH")]
        queries += [re.split(r"[\s(.,-]", q)[0] for q in queries]     # "Langnau" finds Langnau-Gattikon
        st = origin_stop(list(dict.fromkeys(queries)), feats[bfs]["geometry"])
        if not st:
            keep(bfs, base[0] if base else bfs)
            continue
        runs = []
        for dd in days:
            d = fetch_json(TRANSPORT + "?" + urllib.parse.urlencode({"from": st["id"], "to": HB, "date": dd, "time": "07:00", "limit": 16}))
            cons = [parse_connection(c) for c in (d or {}).get("connections") or [] if c.get("duration") and (c.get("from") or {}).get("departure")]
            if cons:
                peak = [c for c in cons if "07:00" <= c["dep"] < "08:00"]
                runs.append((min(peak or cons, key=lambda c: (c["min"], c["transfers"])), cons, peak, dd))
            time.sleep(0.2)
        if not runs:
            keep(bfs, st["name"])
            continue
        best, cons, peak, day_used = min(runs, key=lambda r: (r[0]["min"], r[0]["transfers"]))
        rail = [c for c in peak if c["rail"]]
        c = st.get("coordinate") or {}
        x, y = c.get("x"), c.get("y")
        lat, lon = (x, y) if (x is not None and y is not None and x > y) else (y, x)
        out[bfs] = {"min": best["min"], "transfers": best["transfers"], "stop": st["name"], "sid": st.get("id"),
                    "lat": round(lat, 5) if lat is not None else None, "lon": round(lon, 5) if lon is not None else None,
                    "perHour": len({c["dep"] for c in peak}),                       # all modes
                    "trainsPerHour": len({c["dep"] for c in rail}),                 # first ride by train
                    "directTrains": len({c["dep"] for c in rail if c["legs"] == 1}),
                    "day": day_used}
        for c in cons:
            cats.update(c["cats"])
        time.sleep(0.3)
    print(f"transit: {len(out)} municipalities, date {day}; Adliswil {out.get('131')}")
    print(f"  no stop or no answer: {failed or 'none'}; previous value kept: {kept or 'none'}")
    print(f"  vehicle categories seen: {sorted(cats)}; not classified as rail: {sorted(cats - RAIL)}")
    if len(out) - len(kept) < 140:
        raise RuntimeError("too few municipalities with transit data")
    return out, {"date": day, "dates": days, "window": "07:00-08:00", "to": HB}


def load_photos(bfs_list):
    """One openly licensed photo per municipality: Wikidata 'image' (P18) of the item with the Swiss
    municipality code (P771), licence and author from Wikimedia Commons. Only CC and public-domain files."""
    import urllib.parse
    vals = " ".join('"%s"' % b for b in bfs_list)
    q = "SELECT ?bfs ?img WHERE { ?item wdt:P771 ?bfs; wdt:P18 ?img. VALUES ?bfs { %s } }" % vals
    d = fetch_json("https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q, "format": "json"}))
    if not d:
        raise RuntimeError("Wikidata query failed")
    files = {}
    for r in d["results"]["bindings"]:
        b, img = r["bfs"]["value"], urllib.parse.unquote(r["img"]["value"].rsplit("/", 1)[-1])
        files.setdefault(b, img)
    out, titles, info = {}, sorted(set(files.values())), {}
    for i in range(0, len(titles), 40):
        part = titles[i:i + 40]
        api = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
            "action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": "900",
            "titles": "|".join("File:" + t for t in part)})
        j = fetch_json(api) or {}
        norm = {n["to"]: n["from"] for n in j.get("query", {}).get("normalized", [])}
        for p in j.get("query", {}).get("pages", {}).values():
            ii = (p.get("imageinfo") or [{}])[0]
            m = ii.get("extmetadata", {})
            lic = re.sub(r"<[^>]+>", "", (m.get("LicenseShortName") or {}).get("value", "")).strip()
            if not re.search(r"CC|Public domain|PD", lic, re.I) or "NC" in lic or "ND" in lic:
                continue
            artist = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", (m.get("Artist") or {}).get("value", ""))).strip()[:80]
            key = norm.get(p.get("title"), p.get("title", "")).replace("File:", "", 1).replace("_", " ")
            info[key] = {"src": ii.get("thumburl") or ii.get("url"), "page": ii.get("descriptionurl"),
                         "by": artist or "unknown", "lic": lic}
        time.sleep(1)
    for b, f in files.items():
        x = info.get(f.replace("_", " "))
        if x and x["src"]:
            out[b] = x
    print(f"photos: {len(out)} of {len(bfs_list)} municipalities")
    return out


def main():
    prices, names = load_prices()
    feats = load_boundaries()
    latest = {bfs for kind in prices.values() for bfs, s in kind.items() if s and max(map(int, s)) >= date.today().year - 3}
    missing = sorted(latest - set(feats), key=int)
    print(f"municipalities with recent prices but no boundary: {missing or 'none'}")
    for bfs, f in feats.items():
        f["properties"]["sname"] = f["properties"]["name"]
        f["properties"]["name"] = names.get(bfs) or f["properties"]["name"]
    try:
        with open(OUT, encoding="utf-8") as fh:
            previous = json.load(fh)
    except (FileNotFoundError, ValueError):
        previous = {}
    try:
        tax = load_taxes(set(feats))
    except Exception as e:                    # keep the last good values rather than dropping the layer
        print("WARNING taxes failed, keeping previous values:", e)
        tax = previous.get("tax", {})
    extra = {}
    for key, url in PORTRAIT.items():
        try:
            extra[key] = load_portrait(url, set(feats))
        except Exception as e:
            print(f"WARNING {key} failed, keeping previous values:", e)
            extra[key] = previous.get(key, {})
    try:
        transit, transit_meta = load_transit(feats, names, previous.get("transit"), (previous.get("transitMeta") or {}).get("date"))
    except Exception as e:
        print("WARNING transit failed, keeping previous values:", e)
        transit, transit_meta = previous.get("transit", {}), previous.get("transitMeta", {})
    for f in feats.values():
        f["properties"].pop("sname", None)
    try:
        photos = load_photos(sorted(feats, key=int))
        if len(photos) < 20:
            raise RuntimeError(f"only {len(photos)} photos")
    except Exception as e:
        print("WARNING photos failed, keeping previous values:", e)
        photos = previous.get("photos", {})
    value, value_models = previous.get("value", {}), previous.get("valueModel", {})
    try:
        import value_model
        value, value_models = value_model.build({"prices": prices, "tax": tax, "transit": transit,
                                                 "geo": {"features": list(feats.values())}})
    except Exception as e:
        print("WARNING value model failed, keeping previous values:", e)
    data = {"source": {
                "prices": "Amt für Statistik und Daten Kanton Zürich, Handänderungsstatistik (opendata.swiss: " + DATASET + "), median prices",
                "boundaries": "swisstopo swissBOUNDARIES3D via api3.geo.admin.ch",
                "tax": "Statistisches Amt Kanton Zürich, Steuerfüsse der Zürcher Gemeinden (Steuerfuss natürliche Personen ohne Kirche)",
                "transit": "Swiss public transport timetable via transport.opendata.ch",
                "income": "Statistisches Amt Kanton Zürich, Gemeindeporträt: median taxable income of natural persons (federal tax statistics)",
                "taxcap": "Statistisches Amt Kanton Zürich, Gemeindeporträt: tax capacity per inhabitant",
                "photos": "Wikidata (image of each municipality) and Wikimedia Commons; author and licence per photo"},
            "prices": prices,
            "tax": tax,
            "income": extra["income"],
            "taxcap": extra["taxcap"],
            "transit": transit,
            "transitMeta": transit_meta,
            "value": value,
            "valueModel": value_models,
            "photos": photos,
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
