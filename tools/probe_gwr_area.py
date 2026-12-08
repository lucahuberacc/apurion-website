# Probe: does the public GWR download (BFS, Stufe A) contain the floor area of each dwelling (WAREA)?
# If yes, print the median dwelling size per municipality: all dwellings, and dwellings in multi-dwelling
# buildings built since 2000 (closer to the flats that are sold as condominiums). Read only, writes nothing.
import urllib.request, zipfile, io, csv, statistics

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
SHOW = {"261": "Zürich", "230": "Winterthur", "118": "Rüti", "191": "Dübendorf", "52": "Bassersdorf",
        "6621": "Genève", "6643": "Vernier", "6640": "Lancy"}

def med(v):
    return round(statistics.median(v)) if v else None

for c in ("zh", "ge"):
    u = f"https://public.madd.bfs.admin.ch/{c}.zip"
    try:
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read()))
    except Exception as e:
        print("ERR", u, e); continue
    print("FILES", c, z.namelist())
    gn = next(n for n in z.namelist() if n.lower().startswith("gebaeude"))
    wn = next((n for n in z.namelist() if n.lower().startswith("wohnung")), None)
    if not wn:
        print("NO dwelling file in", c); continue
    bld = {}
    with z.open(gn) as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="\t"):
            bld[r.get("EGID")] = (r.get("GBAUJ") or "", r.get("GANZWHG") or "0", r.get("GKAT") or "")
    with z.open(wn) as fh:
        rd = csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="\t")
        print("DWELLING FIELDS", c, rd.fieldnames)
        allv, newv, n, with_area = {}, {}, 0, 0
        for r in rd:
            n += 1
            a = (r.get("WAREA") or "").strip()
            if not a or (r.get("WSTAT") and r.get("WSTAT") != "3004"):   # existing dwellings with an area only
                continue
            try:
                a = float(a)
            except ValueError:
                continue
            if not 15 <= a <= 400:
                continue
            with_area += 1
            b = r.get("GGDENR") or ""
            allv.setdefault(b, []).append(a)
            gbauj, ganz, _ = bld.get(r.get("EGID"), ("", "0", ""))
            if gbauj.isdigit() and int(gbauj) >= 2000 and ganz.isdigit() and int(ganz) >= 3:
                newv.setdefault(b, []).append(a)
    print(f"DWELLINGS {c}: {n} rows, {with_area} with plausible WAREA ({with_area / max(n, 1):.0%})")
    allflat = [x for v in allv.values() for x in v]; newflat = [x for v in newv.values() for x in v]
    print(f"CANTON {c}: median all {med(allflat)} m2 (n={len(allflat)}); multi-dwelling since 2000 {med(newflat)} m2 (n={len(newflat)})")
    for b, name in SHOW.items():
        if b in allv:
            print(f"MUN {b} {name}: all {med(allv[b])} m2 (n={len(allv[b])}); new multi {med(newv.get(b, []))} m2 (n={len(newv.get(b, []))})")
    small = sum(1 for b in allv if len(newv.get(b, [])) < 30)
    print(f"MUNICIPALITIES {c}: {len(allv)} with data; {small} with fewer than 30 new multi-dwelling flats")
