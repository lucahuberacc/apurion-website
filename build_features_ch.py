#!/usr/bin/env python3
"""Switzerland-wide location inputs per municipality (any canton), for the transfer price model.
Output: data/features_ch.json {bfs: {...}} and data/land_ext.json (open land prices of other cantons).
Only inputs that exist for every municipality, computed the same way everywhere:
- GWR (BFS public download, all cantons): dwelling-weighted centre, building age, new-build share, single-family share
- Public transport (transport.opendata.ch): nearest station, minutes and trains/h to the nearest major centre
- Car (FOSSGIS OSRM): minutes to the nearest major centre
- Lakes (OSM via Overpass, ≥ 1 km²): distance, height above the lake; elevation (swisstopo)
- BFS regional portraits 2021: population growth, foreigners, 65+, density, vacancy, new dwellings, social assistance
- Jobs within reach (portrait jobs × exp(−d/8 km) over all Swiss municipalities)
- ESTV direct federal tax 2023 per municipality: taxable income per taxpayer (structure logged, parsed if found)
Usage: python build_features_ch.py zh bl tg
"""
import csv, io, json, math, re, sys, time, urllib.parse, urllib.request, zipfile
from datetime import date, timedelta

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
TARGET = [c.lower() for c in (sys.argv[1:] or ["zh", "bl", "tg"])]
ALL = ["zh", "be", "lu", "ur", "sz", "ow", "nw", "gl", "zg", "fr", "so", "bs", "bl", "sh", "ar", "ai", "sg", "gr", "ag", "tg",
       "ti", "vd", "vs", "ne", "ge", "ju"]
CENTRES = {"Zürich HB": (47.3779, 8.5403), "Basel SBB": (47.5476, 7.5897), "Bern": (46.9490, 7.4391),
           "Luzern": (47.0502, 8.3102), "St. Gallen": (47.4232, 9.3697), "Winterthur": (47.4999, 8.7240),
           "Genève": (46.2102, 6.1424), "Lausanne": (46.5167, 6.6291)}
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"]


def get(url, data=None, timeout=300):
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=timeout) as r:
        return r.read()


def jget(url, tries=3):
    for k in range(tries):
        try:
            return json.loads(get(url, timeout=60))
        except Exception as e:
            last = e; time.sleep(2 + 3 * k)
    raise last


def lv95_to_wgs(e, n):
    y = (e - 2600000) / 1e6; x = (n - 1200000) / 1e6
    lon = 2.6779094 + 4.728982 * y + 0.791484 * y * x + 0.1306 * y * x * x - 0.0436 * y ** 3
    lat = 16.9023892 + 3.238272 * x - 0.270978 * y * y - 0.002528 * x * x - 0.0447 * y * y * x - 0.0140 * x ** 3
    return lat * 100 / 36, lon * 100 / 36


def wgs_to_lv95(lat, lon):
    p = (lat * 3600 - 169028.66) / 10000; l = (lon * 3600 - 26782.5) / 10000
    e = 2600072.37 + 211455.93 * l - 10938.51 * l * p - 0.36 * l * p * p - 44.54 * l ** 3
    n = 1200147.07 + 308807.95 * p + 3745.25 * l * l + 76.63 * p * p - 194.56 * l * l * p + 119.79 * p ** 3
    return e, n


def km(a, b):
    dy = (a[0] - b[0]) * 111.2; dx = (a[1] - b[1]) * 111.2 * math.cos(math.radians(46.8))
    return math.hypot(dx, dy)


def norm(s):
    return re.sub(r"[^a-z0-9%|]", "", str(s).lower().replace("ä", "a").replace("ö", "o").replace("ü", "u"))


def main():
    import os
    if os.environ.get("ONLY") == "names":   # official municipality names (BFS commune register)
        rows = list(csv.DictReader(io.StringIO(get("https://www.agvchapp.bfs.admin.ch/api/communes/levels?date=01-01-2026&format=csv").decode("utf-8-sig"))))
        print(list(rows[0].keys())[:12])
        idc = next(c for c in rows[0] if c.upper() in ("BFS CODE", "BFSNR", "GDENR", "BFS_NR", "BFS-NR") or "BFS" in c.upper())
        nc = next(c for c in rows[0] if c.lower() in ("name", "gemeindename", "commune", "gdename") or "name" in c.lower())
        doc = json.load(open("data/features_ch.json"))
        for r in rows:
            b = str(r[idc]).strip()
            if b in doc["byBfs"]:
                doc["byBfs"][b]["name"] = r[nc]
        json.dump(doc, open("data/features_ch.json", "w"), ensure_ascii=False, separators=(",", ":"))
        print("names:", sum(1 for v in doc["byBfs"].values() if v.get("name"))); return
    if os.environ.get("ONLY") == "blapt":   # BL average apartment sale prices by district, rooms and year (level check)
        raw = get("https://data.bl.ch/api/v2/catalog/datasets/10210/exports/csv?use_labels=true").decode("utf-8-sig")
        open("data/bl_apartments.csv", "w").write(raw); print(raw[:400]); return
    if os.environ.get("ONLY") == "estv":
        doc = json.load(open("data/features_ch.json")); out = doc["byBfs"]
        estv(out)
        json.dump(doc, open("data/features_ch.json", "w"), ensure_ascii=False, separators=(",", ":"))
        return
    out, cent, canton_of = {}, {}, {}
    # ---------------- GWR, all cantons (centres for everyone, building stats for target cantons)
    for c in ALL:
        try:
            z = zipfile.ZipFile(io.BytesIO(get(f"https://public.madd.bfs.admin.ch/{c}.zip", timeout=900)))
            name = next(n for n in z.namelist() if n.lower().startswith("gebaeude") and n.lower().endswith((".csv", ".txt")))
            agg = {}
            with z.open(name) as fh:
                for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="\t"):
                    b = r.get("GGDENR"); w = r.get("GANZWHG") or "0"
                    if not b or not w.isdigit() or int(w) == 0:
                        continue
                    w = int(w); a = agg.setdefault(b, {"e": 0, "n": 0, "w": 0, "new": 0, "ys": [], "sfh": 0})
                    try:
                        a["e"] += float(r["GKODE"]) * w; a["n"] += float(r["GKODN"]) * w
                    except (ValueError, KeyError):
                        continue
                    a["w"] += w; y = r.get("GBAUJ") or ""
                    if y.isdigit():
                        a["ys"].append((int(y), w)); a["new"] += w if int(y) >= 2010 else 0
                    if r.get("GKLAS") == "1110":
                        a["sfh"] += w
            for b, a in agg.items():
                cent[b] = lv95_to_wgs(a["e"] / a["w"], a["n"] / a["w"]); canton_of[b] = c
                if c in TARGET:
                    ys = sorted(a["ys"]); tot = sum(w for _, w in ys); acc = 0; med = None
                    for y, w in ys:
                        acc += w
                        if acc >= tot / 2:
                            med = y; break
                    out[b] = {"canton": c, "lat": round(cent[b][0], 5), "lon": round(cent[b][1], 5), "dwellings": a["w"],
                              "newShare": round(a["new"] / a["w"], 3), "medYear": med, "sfhShare": round(a["sfh"] / a["w"], 3)}
            print("GWR", c, len(agg))
        except Exception as e:
            print("WARNING GWR", c, repr(e)[:150])
    print("target municipalities:", len(out), {c: sum(1 for v in out.values() if v["canton"] == c) for c in TARGET})

    # ---------------- regional portraits 2021 (all municipalities) + jobs within reach
    jobs = {}
    try:
        import openpyxl
        j = jget("https://dam-api.bfs.admin.ch/hub/api/dam/assets?orderNr=je-d-21.03.01&limit=5")
        items = j.get("data") or j
        aid = sorted(((str((it.get("bfs") or {}).get("embargo", "")), it.get("ids", {}).get("damId")) for it in items), reverse=True)[0][1]
        wb = openpyxl.load_workbook(io.BytesIO(get(f"https://dam-api.bfs.admin.ch/hub/api/dam/assets/{aid}/master")), read_only=True, data_only=True)
        rows = list(wb.worksheets[0].iter_rows(values_only=True))
        first = next(i for i, r in enumerate(rows[:30]) if r and r[0] is not None and str(r[0]).strip().split(".")[0].isdigit())
        hdr = [norm(x) for x in rows[first - 3]] if first >= 3 else []
        hdr = [norm(x) for x in next(r for r in rows[:first][::-1] if r and r[0] and "gemeinde" in norm(r[0]))]
        want = {"popChg": "veranderungin%", "foreign": "auslanderin%", "age65": "65jahreundmehr", "density": "dichte",
                "jobs": "beschaftigtetotal", "vacancy": "leerwohnungs", "newDw": "neugebautewohnungen", "social": "sozialhilfequote"}
        col = {k: next(j for j, h in enumerate(hdr) if v in h) for k, v in want.items()}
        print("portrait columns:", {k: hdr[j] for k, j in col.items()})
        for r in rows[first:]:
            if not r or r[0] is None:
                continue
            b = str(r[0]).strip().split(".")[0]
            vals = {}
            for k, j in col.items():
                try:
                    vals[k] = float(r[j])
                except (TypeError, ValueError):
                    pass
            if "jobs" in vals:
                jobs[b] = vals.pop("jobs")
            if b in out:
                out[b].update({k: round(v, 3) for k, v in vals.items()})
        for b in out:
            o = cent[b]
            out[b]["jobsReach"] = round(sum(n * math.exp(-km(o, cent[x]) / 8) for x, n in jobs.items() if x in cent))
            out[b]["jobsLocal"] = jobs.get(b)
        print("portrait matched:", sum(1 for v in out.values() if "foreign" in v), "jobs municipalities:", len(jobs))
    except Exception as e:
        print("WARNING portrait", repr(e)[:200])

    # ---------------- lakes (whole of Switzerland) + elevation
    try:
        la = [v["lat"] for v in out.values()]; lo = [v["lon"] for v in out.values()]
        bb = f"{min(la)-0.15},{min(lo)-0.2},{max(la)+0.15},{max(lo)+0.2}"
        q = f'[out:json][timeout:240];(way["natural"="water"]["water"="lake"]({bb});relation["natural"="water"]["water"="lake"]({bb}););out geom;'
        j = None
        for u in OVERPASS * 2:
            try:
                j = json.loads(get(u, urllib.parse.urlencode({"data": q}).encode(), timeout=300)); break
            except Exception as e:
                print("overpass failed", u, repr(e)[:80])
        lakes = []
        for el in j["elements"]:
            pts = [(g["lat"], g["lon"]) for g in el.get("geometry", [])] if el["type"] == "way" else \
                [(g["lat"], g["lon"]) for m in el.get("members", []) if m.get("role") == "outer" for g in m.get("geometry", [])]
            if len(pts) < 4:
                continue
            xs = [(p[1] - pts[0][1]) * 111.2 * math.cos(math.radians(46.8)) for p in pts]; ys = [(p[0] - pts[0][0]) * 111.2 for p in pts]
            area = abs(sum(xs[i] * ys[i - 1] - xs[i - 1] * ys[i] for i in range(len(pts)))) / 2
            if area >= 1:
                lakes.append(pts[::3])
        print("lakes ≥ 1 km²:", len(lakes))
        for b, v in out.items():
            o = cent[b]; best = min(((km(o, p), p) for l in lakes for p in l), default=(99, None))
            v["lakeKm"] = round(best[0], 2); v["_lp"] = best[1]
    except Exception as e:
        print("WARNING lakes", repr(e)[:200])
    try:
        def h(lat, lon):
            e, n = wgs_to_lv95(lat, lon)
            return float(jget(f"https://api3.geo.admin.ch/rest/services/height?easting={e:.0f}&northing={n:.0f}&sr=2056")["height"])
        for b, v in out.items():
            v["elev"] = round(h(*cent[b]))
            if v.get("_lp") and v.get("lakeKm", 99) < 6:
                v["aboveLake"] = max(0, round(v["elev"] - h(*v["_lp"])))
            time.sleep(0.1)
        print("elevation done")
    except Exception as e:
        print("WARNING elevation", repr(e)[:200])

    # ---------------- car minutes to the nearest major centre (OSRM)
    try:
        names = list(CENTRES); bl = list(out)
        for i in range(0, len(bl), 90):
            part = bl[i:i + 90]
            coords = [f"{CENTRES[n][1]},{CENTRES[n][0]}" for n in names] + [f"{cent[b][1]},{cent[b][0]}" for b in part]
            url = ("https://routing.openstreetmap.de/routed-car/table/v1/driving/" + ";".join(coords) + "?sources=" +
                   ";".join(str(len(names) + k) for k in range(len(part))) + "&destinations=" + ";".join(str(k) for k in range(len(names))))
            j = jget(url)
            for k, b in enumerate(part):
                row = [(v, names[m]) for m, v in enumerate(j["durations"][k]) if v is not None]
                if row:
                    v, n = min(row); out[b]["carCentre"] = round(v / 60); out[b]["centre"] = n
            time.sleep(1.2)
        print("car done")
    except Exception as e:
        print("WARNING car", repr(e)[:200])

    # ---------------- public transport to that centre (Tuesday 07:00–07:59)
    try:
        d = date.today(); d += timedelta(days=(1 - d.weekday()) % 7 or 7)
        for k, (b, v) in enumerate(out.items()):
            try:
                o = cent[b]
                st = jget(f"https://transport.opendata.ch/v1/locations?x={o[0]:.5f}&y={o[1]:.5f}&type=station")
                sts = [s for s in st.get("stations", []) if s.get("id") and s.get("coordinate", {}).get("x")]
                if not sts:
                    continue
                s = sts[0]; v["stop"] = s["name"]
                dest = v.get("centre") or min(CENTRES, key=lambda n: km(o, CENTRES[n]))
                c = jget("https://transport.opendata.ch/v1/connections?" + urllib.parse.urlencode(
                    {"from": s["id"], "to": f"{CENTRES[dest][0]},{CENTRES[dest][1]}", "date": d.isoformat(), "time": "07:00", "limit": 6}))
                mins, n_hour, n_train = [], 0, 0
                for con in c.get("connections", []):
                    dep = (con.get("from") or {}).get("departure") or ""
                    dm = re.match(r"(\d+)d(\d+):(\d+)", con.get("duration") or "")
                    if not dm:
                        continue
                    mins.append(int(dm.group(1)) * 1440 + int(dm.group(2)) * 60 + int(dm.group(3)))
                    if "T07:" in dep:
                        n_hour += 1
                        first = next((x for x in con.get("sections", []) if x.get("journey")), None)
                        if first and (first["journey"].get("category") or "") in ("S", "IR", "IC", "RE", "R", "ICE", "EC", "TGV", "PE", "SN"):
                            n_train += 1
                if mins:
                    v["ptMin"] = min(mins); v["ptPerHour"] = n_hour; v["ptTrains"] = n_train
            except Exception as e:
                print("pt failed", b, repr(e)[:80])
            time.sleep(0.8)
        print("public transport done:", sum(1 for v in out.values() if "ptMin" in v))
    except Exception as e:
        print("WARNING pt", repr(e)[:200])

    estv(out)

    # ---------------- open land prices of other cantons (test targets)
    ext = {}
    try:
        raw = get("https://data.bl.ch/api/v2/catalog/datasets/10200/exports/csv?use_labels=true").decode("utf-8-sig")
        rd = list(csv.DictReader(io.StringIO(raw), delimiter=";"))
        print("BL land columns:", list(rd[0].keys()), rd[0])
        ext["bl"] = rd
    except Exception as e:
        print("WARNING BL land", repr(e)[:200])
    try:
        pk = jget("https://ckan.opendata.swiss/api/3/action/package_show?id=thurgauer-bodenpreis-basisdaten")
        res = pk["result"]["resources"]
        print("TG resources:", [(r.get("format"), r.get("download_url") or r.get("url")) for r in res][:8])
        csvr = next((r for r in res if (r.get("format") or "").upper() == "CSV"), None)
        if csvr:
            raw = get(csvr.get("download_url") or csvr["url"]).decode("utf-8-sig")
            dl = ";" if raw.count(";") > raw.count(",") else ","
            rd = list(csv.DictReader(io.StringIO(raw), delimiter=dl))
            print("TG land columns:", list(rd[0].keys()), rd[0])
            ext["tg"] = rd
    except Exception as e:
        print("WARNING TG land", repr(e)[:200])

    for v in out.values():
        v.pop("_lp", None)
    json.dump({"generated": time.strftime("%Y-%m-%d"), "cantons": TARGET, "byBfs": out}, open("data/features_ch.json", "w"),
              ensure_ascii=False, separators=(",", ":"))
    json.dump(ext, open("data/land_ext.json", "w"), ensure_ascii=False, separators=(",", ":"))
    keys = ["newShare", "foreign", "jobsReach", "lakeKm", "elev", "carCentre", "ptMin", "ptTrains"]
    print("filled:", {k: sum(1 for v in out.values() if v.get(k) is not None) for k in keys})


def estv(out):
    # ---------------- ESTV direct federal tax 2023: taxpayers by class of net income, all municipalities
    try:
        import openpyxl
        page = get("https://www.estv.admin.ch/de/statistiken-natuerliche-personen-gemeinden-1983-bis-heute").decode("utf-8", "ignore")
        links = sorted(set(re.findall(r'href="([^"]+gemeinden-2023-\d+\.xlsx)"', page)))
        best = None
        for l in links:
            url = l if l.startswith("http") else "https://www.estv.admin.ch" + l
            wb = openpyxl.load_workbook(io.BytesIO(get(url)), read_only=True, data_only=True)
            for sn in wb.sheetnames[2:]:
                rows = list(wb[sn].iter_rows(values_only=True))
                hi = next((k for k, r in enumerate(rows[:10]) if r and str(r[0] or "").startswith("Kanton")), None)
                if hi is None:
                    continue
                title = " ".join(str(x) for x in rows[0][:8] if x) + " | " + " ".join(str(x) for x in rows[1][:8] if x)
                zr = next((r for r in rows[hi + 1:] if r and str(r[2] or "").strip() == "261"), None)
                tot = sum(float(x) for x in zr[4:] if isinstance(x, (int, float))) if zr else 0
                print("ESTV", l.rsplit("/", 1)[-1], sn, "Zürich total", round(tot), "|", title[:160], "| classes", [str(x) for x in rows[hi][4:]])
                counts = 1000 < tot < 5e6                        # number of taxpayers, not CHF amounts
                if counts and "normalf" in title.lower() and "mit und ohne" in title.lower() and (best is None or tot > best[0]):
                    best = (tot, l, sn, rows, hi)
        if best:
            tot, l, sn, rows, hi = best
            print("ESTV using", l.rsplit("/", 1)[-1], sn)
            heads = [str(x) for x in rows[hi][4:]]
            def bounds(h):
                nums = [float(x.replace("'", "")) for x in re.findall(r"[\d']+", h)]
                if not nums:
                    return None
                return (nums[0], nums[1]) if len(nums) > 1 else ((0, 0) if nums[0] == 0 else (nums[0], nums[0] * 2))
            bnd = [bounds(h) for h in heads]
            for r in rows[hi + 1:]:
                b = str(r[2] or "").strip()
                if b not in out:
                    continue
                cnt = [float(x) if isinstance(x, (int, float)) else 0.0 for x in r[4:4 + len(bnd)]]
                n = sum(c for c, bd in zip(cnt, bnd) if bd is not None)   # without a "Total" column
                if n < 20:
                    continue
                acc = 0; med = None
                for c, bd in zip(cnt, bnd):
                    if bd is None:
                        continue
                    if acc + c >= n / 2 and c > 0:
                        med = bd[0] + (n / 2 - acc) / c * (bd[1] - bd[0]); break
                    acc += c
                top = sum(c for c, bd in zip(cnt, bnd) if bd and bd[0] >= 200000) / n
                out[b]["incMed"] = round(med) if med else None
                out[b]["incTop"] = round(top, 4)
            print("ESTV income for", sum(1 for v in out.values() if v.get("incMed")), "municipalities")
    except Exception as e:
        print("WARNING ESTV", repr(e)[:200])



if __name__ == "__main__":
    main()
