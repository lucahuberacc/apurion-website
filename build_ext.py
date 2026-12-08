#!/usr/bin/env python3
"""Measured prices of other cantons, per municipality and year -> data/ext.json (map layer).
- Genève (OCSTAT, Statistique des transactions immobilières): median house price (T 05.05.1.3.03) and
  median free-market apartment price per m2 (T 05.05.1.4.03), since 1990; small communes reported in groups.
- Basel-Landschaft (data.bl.ch 10200): average price of residential building land per m2, since 1979.
- Thurgau (data.tg.ch dfs-sv-1): assessed land price ranges for single-family-house zones (mid-point).
Use of OCSTAT results is allowed with mention of the source."""
import importlib.util, io, json, os, re, unicodedata, urllib.parse, urllib.request
from datetime import date
import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("upd", os.path.join(HERE, "update-data.py"))
upd = importlib.util.module_from_spec(spec); spec.loader.exec_module(upd)
OC = "https://statistique.ge.ch/statistique/tel/domaines/05/05_05/"
CANTONS = {"ge": ("GE", (5.95, 46.12, 6.32, 46.38), 6601, 6699),
           "bl": ("BL", (7.32, 47.33, 7.97, 47.57), 2761, 2899),
           "tg": ("TG", (8.66, 47.37, 9.50, 47.70), 4401, 4999)}

def norm(s):
    s = re.sub(r"\s*\([^)]*\)\s*$", "", str(s).strip())
    s = re.sub(r"^(le|la|les)\s+", "", s, flags=re.I)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s.replace("saint", "st"))

def boundaries(code, bbox, lo, hi, year):
    best = {}
    for page in range(300):
        q = {"geometryType": "esriGeometryEnvelope", "geometry": ",".join(map(str, bbox)), "imageDisplay": "1000,1000,96",
             "mapExtent": ",".join(map(str, bbox)), "tolerance": "0", "layers": f"all:{upd.LAYER}", "sr": "4326",
             "returnGeometry": "true", "geometryFormat": "geojson", "offset": str(page * 50), "timeInstant": str(year)}
        res = json.loads(upd.get(upd.GEO + "?" + urllib.parse.urlencode(q))).get("results", [])
        if not res:
            break
        for f in res:
            p = f.get("properties") or {}
            if p.get("kanton") and p.get("kanton") != code:
                continue
            if p.get("objektart_lookup") not in (None, "", "gemeindegebiet", "politische_gemeinde"):
                continue
            b = upd.num(p.get("gde_nr") or p.get("bfs_nummer"))
            if b is None or not lo <= b <= hi or not f.get("geometry"):
                continue
            b = str(int(b)); j = upd.num(p.get("jahr")) or 0
            if b not in best or j > best[b][0]:
                best[b] = (j, f, p.get("gemname") or p.get("label") or "")
    return best

def getb(url):
    req = urllib.request.Request(url, headers={"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

def num(v):
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace("'", "").replace(" ", ""))
    except ValueError:
        return None

def ge_table(fname, scale):
    """{year: {name or group-members tuple: median}}; median of the free-market 'Ensemble' block if present."""
    wb = openpyxl.load_workbook(io.BytesIO(getb(OC + fname)), read_only=True, data_only=True)
    out = {}
    for ws in wb.worksheets:
        try:
            year = int(ws.title)
        except ValueError:
            continue
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        hdr = next((i for i, r in enumerate(rows) if any(c == "Médiane" for c in r)), None)
        if hdr is None:
            continue
        med = [j for j, c in enumerate(rows[hdr]) if c == "Médiane"]
        col = med[0]
        blk = next((r for r in rows[max(0, hdr - 4):hdr] if any(isinstance(c, str) and c.startswith("Ensemble") for c in r)), None)
        if blk:                                     # first "Ensemble" block = free market (new + existing)
            e = next(j for j, c in enumerate(blk) if isinstance(c, str) and c.startswith("Ensemble"))
            col = max(m for m in med if m <= e)
        notes = {}
        for r in rows:
            c0 = r[0] if r else None
            m = re.match(r"\((\d+)\)\s*(.+)", str(c0 or ""))
            if m and "," in m.group(2):
                notes[m.group(1)] = [x.strip(" .") for x in m.group(2).split(",")]
        data = {}
        for r in rows[hdr + 1:]:
            c0 = r[0]
            if not isinstance(c0, str) or c0.startswith("(") or c0.startswith("Source") or c0.strip() == "Canton":
                continue
            v = num(r[col]) if col < len(r) else None
            if v is None:
                continue
            g = re.search(r"\((\d+)\)\s*$", c0)
            if g and g.group(1) in notes:
                data[(c0.split("(")[0].strip(),) + tuple(notes[g.group(1)])] = v * scale
            else:
                data[c0.strip()] = v * scale
        out[year] = data
    return out

def ge_size():
    """Typical size of a sold apartment (m2) = canton median price / canton median price per m2 (free market,
    all apartments), average of the last 3 years."""
    try:
        wb = openpyxl.load_workbook(io.BytesIO(getb(OC + "T_05_05_1_4_01.xlsx")), read_only=True, data_only=True)
        med = {}
        for name, scale in (("prix par m2", 1), ("prix", 1000)):
            rows = [list(r) for r in wb[name].iter_rows(values_only=True)]
            hdr = next(i for i, r in enumerate(rows) if "Médiane" in r)
            ens = next(r for r in rows[max(0, hdr - 4):hdr] if any(isinstance(c, str) and c.startswith("Ensemble") for c in r))
            e = next(j for j, c in enumerate(ens) if isinstance(c, str) and c.startswith("Ensemble"))
            col = max(j for j, c in enumerate(rows[hdr]) if c == "Médiane" and j <= e)
            med[name] = {r[0]: num(r[col]) * scale for r in rows[hdr + 1:] if isinstance(r[0], int) and num(r[col])}
        ys = sorted(y for y in med["prix"] if y in med["prix par m2"])[-3:]
        size = sum(med["prix"][y] / med["prix par m2"][y] for y in ys) / len(ys)
        print("GE typical apartment size", round(size, 1), "m2 from", ys)
        return round(size), ys
    except Exception as e:
        print("size table failed", repr(e)[:120])
        return 100, []

def main():
    names, series, geo = {}, {}, []
    for kt, (code, bbox, lo, hi) in CANTONS.items():
        best = {}
        for y in range(date.today().year, date.today().year - 4, -1):
            best = boundaries(code, bbox, lo, hi, y)
            if best:
                break
        print(kt, "boundaries", len(best))
        for b, (_, f, nm) in best.items():
            names[b] = nm
            geo.append({"type": "Feature", "id": b, "properties": {"name": nm, "kt": kt}, "geometry": upd.simplify(f["geometry"])})
    byname = {}
    for f in geo:
        if f["properties"]["kt"] == "ge":
            byname[norm(f["properties"]["name"])] = f["id"]
    def ge_put(tab, key):
        miss = set()
        for y, data in tab.items():
            for k, v in data.items():
                members = k[1:] if isinstance(k, tuple) else [k]
                grp = k[0] if isinstance(k, tuple) else None
                for m in members:
                    b = byname.get(norm(m))
                    if not b:
                        miss.add(m); continue
                    series.setdefault(b, {}).setdefault(key, {})[str(y)] = round(v)
                    if grp:
                        series[b].setdefault("grp_" + key, {})[str(y)] = grp
        print("GE", key, "years", min(tab), "-", max(tab), "unmatched:", sorted(miss)[:20])
    ge_put(ge_table("T_05_05_1_3_03.xlsx", 1000), "efh")
    ge_put(ge_table("T_05_05_1_4_03.xlsx", 1), "m2")
    size, size_years = ge_size()
    for b, s in series.items():
        if "m2" in s:
            s["etw"] = {y: round(v * size, -3) for y, v in s["m2"].items()}
    ext = json.load(open(os.path.join(HERE, "data", "land_ext.json")))
    for r in ext["bl"]:
        v = num(r.get("Quadratmeterpreis_CHF")); b = str(r.get("BFS_Nummer"))
        if v and v > 0 and b in names:
            series.setdefault(b, {}).setdefault("land", {})[str(int(r["Jahr"]))] = round(v)
    tg = {}
    for r in ext["tg"]:
        if r.get("bauzone") == "4 EFH" and r.get("minimum") and r.get("maximum"):
            tg.setdefault(str(r["bfs_nr_gemeinde"]), {})[str(int(r["jahr"]))] = round((float(r["minimum"]) + float(r["maximum"])) / 2)
    for b, s in tg.items():
        if b in names:
            series.setdefault(b, {})["land"] = s
    meta = {"ge": {"name": "Genève", "src": "OCSTAT – Statistique des transactions immobilières", "url": "https://statistique.ge.ch/domaines/05/05_05/tableaux.asp",
                   "note": f"Houses: median sale price. Apartments: published median price per m2 on the free market; the total for a typical sold apartment ({size:.0f} m2) is our estimate, not a published figure. Small municipalities are reported in groups."},
            "bl": {"name": "Basel-Landschaft", "src": "Statistisches Amt BL – Bodenpreisstatistik", "url": "https://data.bl.ch/explore/dataset/10200/",
                   "note": "Average price of residential building land per m2 (sales between private parties)."},
            "tg": {"name": "Thurgau", "src": "Kanton Thurgau – Bodenpreis-Basisdaten", "url": "https://data.tg.ch/explore/dataset/dfs-sv-1/",
                   "note": "Assessed land price for single-family-house zones (middle of the official range), not sale prices."}}
    out = {"updated": date.today().isoformat(), "size": size, "size_years": size_years, "cantons": meta,
           "geo": {"type": "FeatureCollection", "features": geo}, "s": series}
    json.dump(out, open(os.path.join(HERE, "data", "ext.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("written", len(geo), "municipalities,", len(series), "with data")

if __name__ == "__main__":
    main()
