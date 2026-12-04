#!/usr/bin/env python3
"""Location inputs that exist for every Swiss municipality, for the price model that should later
cover cantons without official municipal prices. Output: data/features.json {bfs: {...}}.

Sources (all open):
- Lakes: OpenStreetMap via Overpass (natural=water, water=lake, > 0.5 km²) – © OpenStreetMap contributors, ODbL
- Elevation: swisstopo height service
- Building age: Federal Register of Buildings and Dwellings (GWR), BFS public download per canton
- Car times: FOSSGIS OSRM (OpenStreetMap) to Zürich HB and a set of regional centres
- Municipality type: BFS typology 2012 (9 types), if the BFS commune API answers
Runs in GitHub Actions (manual). Each block fails independently and logs why.
"""
import csv, io, json, math, re, sys, time, urllib.parse, urllib.request, zipfile

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
CANTONS = sys.argv[1:] or ["zh"]
# neighbours whose municipalities count for "jobs within reach"
NEAR = ["zh", "ag", "zg", "sz", "sg", "tg", "sh", "lu", "so", "bl", "bs"]


def get(url, data=None, timeout=300):
    req = urllib.request.Request(url, data=data, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]


def overpass(q):
    last = None
    for u in OVERPASS:
        try:
            return json.loads(get(u, urllib.parse.urlencode({"data": q}).encode(), timeout=240))
        except Exception as e:
            last = e; print("overpass mirror failed:", u, repr(e)[:120])
    raise last


def km(a, b):
    dy = (a[0] - b[0]) * 111.2
    dx = (a[1] - b[1]) * 111.2 * math.cos(math.radians(47))
    return math.hypot(dx, dy)


def rings(f):
    g = f["geometry"]
    return [p[0] for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"])]


def centroid(f):
    r = max(rings(f), key=len)
    return sum(p[1] for p in r) / len(r), sum(p[0] for p in r) / len(r)


def wgs_to_lv95(lat, lon):          # swisstopo approximate formulas (~1 m)
    p = (lat * 3600 - 169028.66) / 10000
    l = (lon * 3600 - 26782.5) / 10000
    e = 2600072.37 + 211455.93 * l - 10938.51 * l * p - 0.36 * l * p * p - 44.54 * l ** 3
    n = 1200147.07 + 308807.95 * p + 3745.25 * l * l + 76.63 * p * p - 194.56 * l * l * p + 119.79 * p ** 3
    return e, n


def main():
    D = json.load(open("data/zh.json"))
    feats = {str(f["id"]): f for f in D["geo"]["features"]}
    origin = {}
    for b, f in feats.items():
        t = D.get("transit", {}).get(b) or {}
        origin[b] = (t["lat"], t["lon"]) if t.get("lat") else centroid(f)
    out = {b: {} for b in feats}

    # ---- lakes
    try:
        lat0 = min(origin[b][0] for b in feats) - 0.1; lat1 = max(origin[b][0] for b in feats) + 0.1
        lon0 = min(origin[b][1] for b in feats) - 0.1; lon1 = max(origin[b][1] for b in feats) + 0.1
        q = f'[out:json][timeout:180];(way["natural"="water"]["water"="lake"]({lat0},{lon0},{lat1},{lon1});' \
            f'relation["natural"="water"]["water"="lake"]({lat0},{lon0},{lat1},{lon1}););out geom;'
        j = overpass(q)
        lakes = []
        for el in j["elements"]:
            pts = []
            if el["type"] == "way":
                pts = [(g["lat"], g["lon"]) for g in el.get("geometry", [])]
            else:
                for m in el.get("members", []):
                    if m.get("role") == "outer":
                        pts += [(g["lat"], g["lon"]) for g in m.get("geometry", [])]
            if len(pts) < 4:
                continue
            # rough area via shoelace in km
            xs = [(p[1] - pts[0][1]) * 111.2 * math.cos(math.radians(47)) for p in pts]
            ys = [(p[0] - pts[0][0]) * 111.2 for p in pts]
            area = abs(sum(xs[i] * ys[i - 1] - xs[i - 1] * ys[i] for i in range(len(pts)))) / 2
            if area >= 0.5:
                lakes.append({"name": el.get("tags", {}).get("name", "?"), "area": area, "pts": pts[::3]})
        print("lakes ≥ 0.5 km²:", [(l["name"], round(l["area"], 1)) for l in sorted(lakes, key=lambda l: -l["area"])][:15])
        for b, f in feats.items():
            o = origin[b]; best = (1e9, None)
            for l in lakes:
                d = min(km(o, p) for p in l["pts"])
                if d < best[0]:
                    best = (d, l)
            out[b]["lakeKm"] = round(best[0], 2)
            # distance to Lake Zurich specifically (the value model prices it separately from small lakes)
            zs = [l for l in lakes if "Zürichsee" in l["name"]] or [max(lakes, key=lambda l: l["area"] if l["area"] < 200 else 0)]
            out[b]["zsKm"] = round(min(km(o, p) for l in zs for p in l["pts"]), 2)
            out[b]["lakeArea"] = round(best[1]["area"], 1) if best[1] else None
            # does the municipality's own area reach a lake (≥ 1 km²)?
            big = [l for l in lakes if l["area"] >= 1]
            ring = max(rings(f), key=len)[::4]
            out[b]["lakeShore"] = int(any(min(km((p[1], p[0]), q) for q in l["pts"]) < 0.3 for l in big for p in ring[::2]))
            out[b]["_lakePt"] = min(((km(o, p), p) for l in big for p in l["pts"]), default=(None, None))[1]
    except Exception as e:
        print("WARNING lakes failed:", e)

    # ---- elevation of the main stop / centre, and of the nearest lake shore (height above lake ~ view proxy)
    try:
        def h(lat, lon):
            e, n = wgs_to_lv95(lat, lon)
            return json.loads(get(f"https://api3.geo.admin.ch/rest/services/height?easting={e:.0f}&northing={n:.0f}&sr=2056"))["height"]
        for i, b in enumerate(feats):
            out[b]["elev"] = round(float(h(*origin[b])))
            lp = out[b].get("_lakePt")
            if lp and out[b].get("lakeKm", 99) < 6:
                out[b]["aboveLake"] = max(0, out[b]["elev"] - round(float(h(*lp))))
            time.sleep(0.15)
        print("elevations done")
    except Exception as e:
        print("WARNING elevation failed:", e)

    # ---- building age from the GWR (per canton download)
    try:
        cent = {}
        for c in sorted(set(CANTONS) | set(NEAR)):
            raw = get(f"https://public.madd.bfs.admin.ch/{c}.zip", timeout=900)
            z = zipfile.ZipFile(io.BytesIO(raw))
            name = next(n for n in z.namelist() if n.lower().startswith("gebaeude") and n.lower().endswith((".csv", ".txt")))
            with z.open(name) as fh:
                rd = csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="\t")
                print("GWR columns:", rd.fieldnames[:40])
                agg = {}
                for r in rd:
                    b = r.get("GGDENR"); w = r.get("GANZWHG") or "0"; y = r.get("GBAUJ") or ""
                    if not w.isdigit() or int(w) == 0:
                        continue
                    try:
                        e_, n_ = float(r["GKODE"]), float(r["GKODN"]); cc = cent.setdefault(b, [0, 0, 0])
                        cc[0] += e_ * int(w); cc[1] += n_ * int(w); cc[2] += int(w)
                    except (KeyError, ValueError):
                        pass
                    if b not in out:
                        continue
                    a = agg.setdefault(b, {"w": 0, "new": 0, "ys": [], "sfh": 0})
                    w = int(w); a["w"] += w
                    if y.isdigit():
                        y = int(y); a["ys"].append((y, w))
                        if y >= 2010:
                            a["new"] += w
                    if r.get("GKAT") == "1021" or (r.get("GKLAS") == "1110"):
                        a["sfh"] += w
            for b, a in agg.items():
                ys = sorted(a["ys"]); tot = sum(w for _, w in ys); acc = 0; med = None
                for y, w in ys:
                    acc += w
                    if acc >= tot / 2:
                        med = y; break
                out[b].update({"dwellings": a["w"], "newShare": round(a["new"] / a["w"], 3), "medYear": med,
                               "sfhShare": round(a["sfh"] / a["w"], 3)})
            print("GWR done for", c, len(agg), "municipalities in the target set,", len(cent), "centroids so far")
        global CENT
        CENT = {b: (v[0] / v[2], v[1] / v[2]) for b, v in cent.items() if v[2]}
    except Exception as e:
        print("WARNING GWR failed:", e)

    # ---- car times to centres (OSRM table)
    try:
        centres = {"zurich": (47.3779, 8.5403), "winterthur": (47.4999, 8.7240), "baden": (47.4761, 8.3077),
                   "aarau": (47.3913, 8.0512), "zug": (47.1736, 8.5153), "luzern": (47.0502, 8.3102),
                   "basel": (47.5476, 7.5897), "olten": (47.3519, 7.9077), "schaffhausen": (47.6979, 8.6326),
                   "rapperswil": (47.2259, 8.8173), "brugg": (47.4810, 8.2085)}
        names = list(centres); bl = list(feats)
        for i in range(0, len(bl), 90):
            part = bl[i:i + 90]
            coords = [f"{centres[n][1]},{centres[n][0]}" for n in names] + [f"{origin[b][1]},{origin[b][0]}" for b in part]
            url = ("https://routing.openstreetmap.de/routed-car/table/v1/driving/" + ";".join(coords) +
                   "?sources=" + ";".join(str(len(names) + k) for k in range(len(part))) +
                   "&destinations=" + ";".join(str(k) for k in range(len(names))))
            j = json.loads(get(url))
            for k, b in enumerate(part):
                row = j["durations"][k]
                out[b]["carZurich"] = round(row[0] / 60) if row[0] is not None else None
                vals = [v for v in row if v is not None]
                out[b]["carCentre"] = round(min(vals) / 60) if vals else None
            time.sleep(1.2)
        print("car times done")
    except Exception as e:
        print("WARNING car times failed:", e)

    # ---- BFS municipality typology (9 types, 2012)
    try:
        url = "https://www.agvchapp.bfs.admin.ch/api/communes/levels?date=01-01-2026&format=csv"
        rows = list(csv.DictReader(io.StringIO(get(url).decode("utf-8-sig"))))
        print("typology columns:", list(rows[0].keys())[:30])
        col = next((c for c in rows[0] if "GDETYP" in c.upper() and "9" in c), None) or \
              next((c for c in rows[0] if "TYP" in c.upper()), None)
        idc = next(c for c in rows[0] if c.upper() in ("BFS CODE", "BFSNR", "GDENR", "BFS_NR", "BFS-NR", "IDENTIFIER") or "BFS" in c.upper())
        for r in rows:
            b = str(r.get(idc, "")).strip()
            if b in out and col:
                out[b]["type9"] = r[col]
        print("typology column used:", col, "id column:", idc)
    except Exception as e:
        print("WARNING typology failed:", e)

    extra(out, feats)
    for b in out:
        out[b].pop("_lakePt", None)
    json.dump({"generated": time.strftime("%Y-%m-%d"), "cantons": CANTONS,
               "sources": "OpenStreetMap contributors (ODbL) via Overpass and FOSSGIS OSRM; swisstopo; BFS GWR; BFS typology",
               "byBfs": out}, open("data/features.json", "w"), ensure_ascii=False, separators=(",", ":"))
    filled = {k: sum(1 for v in out.values() if v.get(k) is not None) for k in
              ["lakeKm", "zsKm", "lakeShore", "elev", "aboveLake", "newShare", "medYear", "sfhShare", "carZurich", "carCentre", "type9"]}
    print("filled:", filled)


CENT = {}


def dam_latest(order):
    """Newest BFS asset for an order number, via the BFS DAM API."""
    j = json.loads(get(f"https://dam-api.bfs.admin.ch/hub/api/dam/assets?orderNr={order}&limit=5"))
    items = j.get("data") or j.get("items") or j
    ids = []
    for it in items:
        i = it.get("ids", {}).get("damId") or it.get("damId") or it.get("id")
        d = (it.get("bfs", {}) or {}).get("embargo") or it.get("publicationDate") or ""
        ids.append((str(d), i))
    ids.sort(reverse=True)
    print("DAM", order, ids[:3])
    return ids[0][1]


def lv95_dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1]) / 1000


def norm(s):
    return re.sub(r"[^a-z0-9%]", "", str(s).lower().replace("ä", "a").replace("ö", "o").replace("ü", "u"))


def extra(out, feats):
    # ---- BFS regional portraits: key figures of all municipalities
    jobs = {}
    try:
        import openpyxl
        aid = dam_latest("je-d-21.03.01")
        wb = openpyxl.load_workbook(io.BytesIO(get(f"https://dam-api.bfs.admin.ch/hub/api/dam/assets/{aid}/master")), read_only=True, data_only=True)
        ws = wb.worksheets[0]
        rows = list(ws.iter_rows(values_only=True))
        first = next(i for i, r in enumerate(rows[:30]) if r and r[0] is not None and str(r[0]).strip().split(".")[0].isdigit())
        for k in range(first):
            print("portrait row", k, [str(x)[:25] for x in rows[k][:40]])
        ncol = max(len(r) for r in rows[:first + 1])
        heads = []
        for j in range(ncol):
            parts = []
            for k in range(first):
                v = rows[k][j] if j < len(rows[k]) else None
                if v is None and k < first - 1:      # carry the category name forward from the left
                    jj = j
                    while jj > 0 and (rows[k][jj] if jj < len(rows[k]) else None) is None:
                        jj -= 1
                    v = rows[k][jj] if jj < len(rows[k]) else None
                parts.append(str(v or ""))
            heads.append(" | ".join(parts))
        hdr_i = first - 1
        print("portrait headers:", [norm(h)[:60] for h in heads])
        want = {"popChg": ["veränderungin%", "veranderungin%"], "foreign": ["ausländerin%", "auslanderin%", "ausländer"], "age65": ["64jahren", "65jahreundmehr", "über64", "65undmehr", "ueber64"],
                "density": ["dichte"], "jobs": ["beschäftigtetotal", "beschaftigtetotal", "beschäftigte|total", "total|beschäftigte"],
                "vacancy": ["leerwohnungsziffer"], "newDw": ["neugebautewohnungen"], "social": ["sozialhilfequote"], "settle": ["siedlungsfläche", "siedlungsflache"]}
        col = {}
        for k, keys in want.items():
            for j, h in enumerate(heads):
                if any(norm(x) in norm(h) for x in keys):
                    col[k] = j; break
        print("portrait columns used:", {k: heads[j][:40] for k, j in col.items()})
        for r in rows[hdr_i + 1:]:
            if not r or r[0] is None:
                continue
            b = str(r[0]).strip().split(".")[0]
            if not b.isdigit():
                continue
            vals = {}
            for k, j in col.items():
                try:
                    vals[k] = float(r[j])
                except (TypeError, ValueError):
                    pass
            if "jobs" in vals:
                jobs[b] = vals["jobs"]
            if b in out:
                out[b].update({k: round(v, 3) for k, v in vals.items() if k != "jobs"})
                if "jobs" in vals:
                    out[b]["jobsLocal"] = vals["jobs"]
        print("portrait rows matched:", sum(1 for b in out if "foreign" in out[b]), "jobs for", len(jobs))
    except Exception as e:
        print("WARNING portrait failed:", repr(e))

    # ---- jobs within reach (distance decay 8 km) using dwelling-weighted centroids
    try:
        if CENT and jobs:
            for b in out:
                if b not in CENT:
                    continue
                acc = sum(n * math.exp(-lv95_dist(CENT[b], CENT[o]) / 8) for o, n in jobs.items() if o in CENT)
                out[b]["jobsReach"] = round(acc)
            print("jobs within reach done")
    except Exception as e:
        print("WARNING jobs reach failed:", repr(e))

    # ---- schools from OpenStreetMap (all, private, international)
    try:
        q = '[out:json][timeout:180];area["ISO3166-2"="CH-ZH"]->.a;(nwr["amenity"="school"](area.a););out center tags;'
        j = overpass(q)
        sch = []
        for el in j["elements"]:
            c = el.get("center") or {"lat": el.get("lat"), "lon": el.get("lon")}
            if c.get("lat") is None:
                continue
            t = el.get("tags", {}); nm = (t.get("name") or "").lower()
            intl = "international" in nm or "isz" in nm.split() or t.get("isced:level") == "IB"
            priv = t.get("operator:type") == "private" or "privat" in nm or intl
            sch.append((c["lat"], c["lon"], priv, intl))
        print("OSM schools:", len(sch), "private", sum(s[2] for s in sch), "international", sum(s[3] for s in sch))
        for b, f in feats.items():
            g = f["geometry"]; polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
            def ins(lat, lon):
                for p in polys:
                    r = p[0]; c = False
                    for i in range(len(r)):
                        x1, y1 = r[i]; x2, y2 = r[i - 1]
                        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                            c = not c
                    if c:
                        return True
                return False
            mine = [s for s in sch if ins(s[0], s[1])]
            o = centroid(f)
            out[b]["schools"] = len(mine)
            out[b]["privSchools"] = sum(s[2] for s in mine)
            dints = [km(o, (s[0], s[1])) for s in sch if s[3]]
            out[b]["intlSchoolKm"] = round(min(dints), 1) if dints else None
    except Exception as e:
        print("WARNING schools failed:", repr(e))

    # ---- cars: share of electric passenger cars (BFS road vehicles by municipality and fuel, PX)
    try:
        raw = None
        for url in ["https://www.pxweb.bfs.admin.ch/DownloadFile.aspx?file=px-x-1103020100_111",
                    "https://www.bfs.admin.ch/bfsstatic/dam/assets/33827764/master",
                    "https://dam-api.bfs.admin.ch/hub/api/dam/assets/33827764/master?lang=de"]:
            try:
                raw = get(url).decode("iso-8859-1"); print("vehicles from", url, len(raw)); break
            except Exception as e:
                print("vehicles source failed:", url, repr(e)[:100])
        if raw is None or "DATA=" not in raw:
            raise RuntimeError("no PX file")
        meta, data = raw.split("DATA=", 1)
        def vals(key):
            m = re.search(r'VALUES\("' + re.escape(key) + r'"\)=(.*?);', meta, re.S)
            return re.findall(r'"([^"]*)"', m.group(1)) if m else []
        stub = re.findall(r'"([^"]*)"', re.search(r"STUB=(.*?);", meta, re.S).group(1))
        head = re.findall(r'"([^"]*)"', re.search(r"HEADING=(.*?);", meta, re.S).group(1))
        dims = stub + head
        lists = [vals(d) for d in dims]
        print("PX dims:", [(d, len(l), l[:4]) for d, l in zip(dims, lists)])
        nums = [x for x in re.split(r"[\s;]+", data.strip()) if x]
        def val(tok):
            try:
                return float(tok)
            except ValueError:
                return None
        sizes = [len(l) for l in lists]
        idx = {d: i for i, d in enumerate(dims)}
        gd = next(d for d in dims if "gemeinde" in d.lower() or "commune" in d.lower())
        fd = next(d for d in dims if "treib" in d.lower() or "carbur" in d.lower())
        vd = next(d for d in dims if "fahrzeuggruppe" in d.lower() or "groupe" in d.lower())
        yd = next(d for d in dims if "jahr" in d.lower() or "ann" in d.lower())
        yi = len(lists[idx[yd]]) - 1
        vi = next(i for i, v in enumerate(lists[idx[vd]]) if "personenwagen" in v.lower())
        fl = lists[idx[fd]]
        fe = [i for i, v in enumerate(fl) if v.lower().startswith("elektr")]
        ft = next((i for i, v in enumerate(fl) if "total" in v.lower()), None)
        strides = [1] * len(sizes)
        for k in range(len(sizes) - 2, -1, -1):
            strides[k] = strides[k + 1] * sizes[k + 1]
        def at(sel):
            return val(nums[sum(sel[k] * strides[k] for k in range(len(sizes)))])
        for gi, gname in enumerate(lists[idx[gd]]):
            m = re.match(r"\.*\s*(\d+)", gname) or re.search(r"(\d{1,4})", gname)
            if not m:
                continue
            b = m.group(1)
            if b not in out:
                continue
            sel = [0] * len(sizes); sel[idx[gd]] = gi; sel[idx[vd]] = vi; sel[idx[yd]] = yi
            tot = 0; ev = 0
            for fi in range(len(fl)):
                sel[idx[fd]] = fi; v = at(sel) or 0
                if ft is not None and fi == ft:
                    continue
                tot += v
                if fi in fe:
                    ev += v
            if tot:
                out[b]["evShare"] = round(ev / tot, 4); out[b]["cars"] = tot
        print("EV shares:", sum(1 for b in out if "evShare" in out[b]), "year", lists[idx[yd]][yi])
    except Exception as e:
        print("WARNING cars failed:", repr(e))

    # ---- income: direct federal tax, statistics per municipality (ESTV) – discover the Excel link
    try:
        page = get("https://www.estv.admin.ch/de/statistiken-natuerliche-personen-gemeinden-1983-bis-heute").decode("utf-8", "ignore")
        links = sorted(set(re.findall(r'href="([^"]+\.(?:xlsx|xls|zip)[^"]*)"', page)))
        yrs = sorted({int(m) for l in links for m in re.findall(r"gemeinde-(\d{4})", l)})
        print("ESTV years:", yrs[-5:])
        print("ESTV newest:", [l.rsplit("/", 1)[-1] for l in links if yrs and str(yrs[-1]) in l])
        import openpyxl
        for l in sorted(l for l in links if "gemeinden-2023-" in l):
            wb = openpyxl.load_workbook(io.BytesIO(get(l if l.startswith("http") else "https://www.estv.admin.ch" + l)), read_only=True, data_only=True)
            ws = wb.worksheets[0]
            rr = list(ws.iter_rows(min_row=1, max_row=12, values_only=True))
            print("ESTV", l.rsplit("/", 1)[-1], "sheets", wb.sheetnames[:5])
            for k, r in enumerate(rr):
                print("   row", k, [str(x)[:22] for x in r[:14]])
    except Exception as e:
        print("WARNING ESTV discovery failed:", repr(e))


if __name__ == "__main__":
    main()
