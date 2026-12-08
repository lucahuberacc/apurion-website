# Validation of the m2 estimate (median price / register size) against measured values:
# Stadt Zürich publishes, per statistical neighbourhood (Quartier), the median sale price of condominiums AND the
# median price per m2 of living area. We estimate the m2 price per neighbourhood exactly like for municipalities
# (median price / median GWR floor area) and compare. Read only; prints the comparison.
import csv, io, json, math, statistics, urllib.parse, urllib.request, zipfile

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
QUART = "https://data.stadt-zuerich.ch/dataset/bau_hae_preis_stockwerkeigentum_stadtquartier_od5157/download/BAU515OD5157.csv"
GWR = "https://public.madd.bfs.admin.ch/zh.zip"
YEARS = ("2023", "2024", "2025")


def get(u, binary=False):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300) as r:
        b = r.read()
    return b if binary else b.decode("utf-8-sig", "replace")


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def lv95_to_wgs84(e, n):  # swisstopo approximate formulas
    y, x = (e - 2600000) / 1e6, (n - 1200000) / 1e6
    lon = 2.6779094 + 4.728982 * y + 0.791484 * y * x + 0.1306 * y * x * x - 0.0436 * y ** 3
    lat = 16.9023892 + 3.238272 * x - 0.270978 * y * y - 0.002528 * x * x - 0.0447 * y * y * x - 0.0140 * x ** 3
    return lon * 100 / 36, lat * 100 / 36


def inside(pt, ring):
    x, y, c = pt[0], pt[1], False
    for i in range(len(ring)):
        x1, y1 = ring[i][:2]; x2, y2 = ring[i - 1][:2]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


# 1) neighbourhood polygons (Stadt Zürich open data, found via opendata.swiss)
polys = []
q = urllib.parse.urlencode({"q": "Statistische Quartiere Stadt Zürich", "rows": 10})
for pkg in json.loads(get("https://ckan.opendata.swiss/api/3/action/package_search?" + q))["result"]["results"]:
    for r in pkg.get("resources", []):
        u = r.get("download_url") or r.get("url") or ""
        if "json" in (r.get("format") or "").lower() or u.lower().endswith("json"):
            try:
                raw = get(u)
                if not raw.lstrip().startswith(("{", "[")):
                    print("NOTJSON", u, raw[:400].replace("\n", " ")); 
                    import re
                    m = re.search(r'https?://[^"\'\s<>]+', raw)
                    if m and m.group(0) != u:
                        raw = get(m.group(0)); print("FOLLOWED", m.group(0))
                g = json.loads(raw)
            except Exception as e:
                print("skip", u, repr(e)[:80]); continue
            feats = (g.get("features") if isinstance(g, dict) else None) or []
            if 20 <= len(feats) <= 40:
                print("POLYGONS", pkg.get("name"), u, len(feats), "props", list(feats[0]["properties"].keys()))
                for f in feats:
                    p = f["properties"]; geom = f["geometry"]
                    name = p.get("qname") or p.get("QNAME") or p.get("name") or p.get("quartier") or next((v for v in p.values() if isinstance(v, str)), "")
                    rings = geom["coordinates"] if geom["type"] == "Polygon" else [pp[0] for pp in geom["coordinates"]]
                    if geom["type"] == "Polygon":
                        rings = [rings[0]]
                    polys.append((name, rings))
                break
    if polys:
        break
print("neighbourhoods", len(polys), [p[0] for p in polys][:5])
wgs = polys and abs(polys[0][1][0][0][0]) < 1000

# 2) register sizes per neighbourhood (dwellings in buildings with 3+ dwellings; since 2000 and all)
z = zipfile.ZipFile(io.BytesIO(get(GWR, True)))
bld = {}
with z.open(next(n for n in z.namelist() if n.lower().startswith("gebaeude"))) as fh:
    for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="\t"):
        if r.get("GGDENR") != "261":
            continue
        e, n = num(r.get("GKODE")), num(r.get("GKODN"))
        if e is None or n is None:
            continue
        pt = lv95_to_wgs84(e, n) if wgs else (e, n)
        qn = next((nm for nm, rings in polys if any(inside(pt, rg) for rg in rings)), None)
        bld[r["EGID"]] = (qn, r.get("GBAUJ") or "", r.get("GANZWHG") or "0")
new, multi = {}, {}
with z.open(next(n for n in z.namelist() if n.lower().startswith("wohnung"))) as fh:
    for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="\t"):
        b = bld.get(r.get("EGID"))
        a = num(r.get("WAREA"))
        if not b or not b[0] or a is None or not 15 <= a <= 400 or (r.get("WSTAT") and r.get("WSTAT") != "3004"):
            continue
        qn, gbauj, ganz = b
        if ganz.isdigit() and int(ganz) >= 3:
            multi.setdefault(qn, []).append(a)
            if gbauj.isdigit() and int(gbauj) >= 2000:
                new.setdefault(qn, []).append(a)
print("assigned buildings", sum(1 for v in bld.values() if v[0]), "of", len(bld))

# 3) measured values per neighbourhood
meas = {}
for x in csv.DictReader(io.StringIO(get(QUART)), delimiter=","):
    if x["Stichtagdatjahr"] in YEARS and num(x["HAPreisWohnflaeche"]) and num(x["HAMedianPreis"]):
        meas.setdefault(x["RaumLang"], []).append((num(x["HAMedianPreis"]), num(x["HAPreisWohnflaeche"]), x["AnzHA"]))

def norm(s):
    return "".join(ch for ch in s.lower() if ch.isalnum())
pn = {norm(nm): nm for nm, _ in polys}
rows = []
for q_, v in meas.items():
    nm = pn.get(norm(q_))
    if not nm or len(new.get(nm, [])) < 30:
        print("no match / too few new flats:", q_, nm, len(new.get(nm or "", [])))
        continue
    price = statistics.mean(p for p, _, _ in v); real = statistics.mean(m for _, m, _ in v)
    est_new = price / statistics.median(new[nm]); est_multi = price / statistics.median(multi[nm])
    rows.append((q_, len(v), round(real), round(est_new), round(100 * (est_new / real - 1)), round(est_multi), round(100 * (est_multi / real - 1))))
for r in sorted(rows, key=lambda r: r[4]):
    print("Q", r)
for k, i in (("since2000", 4), ("allmulti", 6)):
    errs = [r[i] for r in rows]
    if errs:
        print(f"SUMMARY {k}: n={len(errs)} median error {statistics.median(errs)} %, median abs error {statistics.median(abs(e) for e in errs)} %, "
              f"within ±10 %: {sum(abs(e) <= 10 for e in errs)}, within ±20 %: {sum(abs(e) <= 20 for e in errs)}, worst {min(errs)} / {max(errs)} %")
