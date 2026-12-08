"""Price per m2 of living area for apartments, per municipality of the Canton of Zurich -> data/m2.json

Zurich publishes median sale prices of apartments per municipality, but no floor area. So:
- Stadt Zürich: the city publishes the median price per m2 of living area of sold condominiums itself (measured).
- Other municipalities: median sale price / typical size of a sold apartment (estimate).
  Typical size = median floor area (GWR, public data of the Federal Statistical Office) of existing dwellings in
  buildings with 3+ dwellings built since 2000. No correction factor: one city's ratio is no basis for all
  municipalities. Municipalities with fewer than MIN_N such dwellings use the canton-wide median instead.
- Check (tools/probe_m2_validate.py): the same estimate per Stadt Zürich neighbourhood vs the city's measured m2 price;
  result stored in VALID and shown on the site.
- Spread: where the canton publishes quartiles per municipality, Q25/median and Q75/median of the sale prices of the
  latest years; otherwise the canton-wide ratio. It describes how far single sales lie from the median.
"""
import csv, io, json, statistics, sys, urllib.request, zipfile
from datetime import date

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
GWR = "https://public.madd.bfs.admin.ch/zh.zip"
CITY = "https://data.stadt-zuerich.ch/dataset/bau_hae_preis_stockwerkeigentum_gebaeudealter_od5158/download/BAU515OD5158.csv"
MUN = "https://daten.statistik.zh.ch/ogd/daten/ressourcen/KTZH_00003158_00006789.json"
REG = "https://daten.statistik.zh.ch/ogd/daten/ressourcen/KTZH_00003158_00006784.csv"
MIN_N, NEW_FROM, CAL_YEARS = 30, 2000, 3
# Result of tools/probe_m2_validate.py, run 2026-12-08 (neighbourhoods 2023–2025): estimate vs measured m2 price
VALID = {"n": 30, "medianAbsErr": 5.5, "medianErr": 4.5, "in10": 20, "in20": 27, "worst": [-55, 58], "date": "2026-12-08"}


def get(u, binary=False):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300) as r:
        b = r.read()
    return b if binary else b.decode("utf-8-sig", "replace")


def rows_csv(raw):
    d = max((",", ";", "\t"), key=raw.split("\n", 1)[0].count)
    return list(csv.DictReader(io.StringIO(raw), delimiter=d))


def num(x):
    try:
        return float(str(x).replace("'", "").replace(" ", ""))
    except (TypeError, ValueError):
        return None


def gwr_sizes():
    z = zipfile.ZipFile(io.BytesIO(get(GWR, True)))
    bld = {}
    with z.open(next(n for n in z.namelist() if n.lower().startswith("gebaeude"))) as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="\t"):
            bld[r.get("EGID")] = (r.get("GBAUJ") or "", r.get("GANZWHG") or "0", r.get("GGDENR") or "")
    new, allv = {}, {}
    with z.open(next(n for n in z.namelist() if n.lower().startswith("wohnung"))) as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="\t"):
            a = num(r.get("WAREA"))
            if a is None or not 15 <= a <= 400 or (r.get("WSTAT") and r.get("WSTAT") != "3004"):
                continue
            gbauj, ganz, b = bld.get(r.get("EGID"), ("", "0", ""))
            if not b:
                continue
            allv.setdefault(b, []).append(a)
            if gbauj.isdigit() and int(gbauj) >= NEW_FROM and ganz.isdigit() and int(ganz) >= 3:
                new.setdefault(b, []).append(a)
    return new, allv


def city_m2():
    out = {}
    for x in rows_csv(get(CITY)):
        if x.get("BaualterLang_noDM") == "Total" and num(x.get("HAPreisWohnflaeche")) and num(x.get("HAMedianPreis")):
            out[x["Stichtagdatjahr"]] = (num(x["HAMedianPreis"]), num(x["HAPreisWohnflaeche"]))
    return out


def spreads():
    """Q25/median and Q75/median of apartment sale prices: per municipality if published, else canton-wide."""
    per, canton = {}, None
    try:
        d = json.loads(get(MUN))
        recs = d if isinstance(d, list) else next((v for v in d.values() if isinstance(v, list)), [])
        if recs:
            print("municipality JSON keys:", list(recs[0].keys()))
        for r in recs:
            k = {c.lower(): c for c in r}
            b = num(r.get(k.get("geolevelnumber") or k.get("bfs") or "", None))
            q25, med, q75 = (num(r.get(k.get(c, ""), None)) for c in ("q25", "median", "q75"))
            yr = str(r.get(k.get("ref_jahr") or k.get("jahr") or k.get("year") or "", ""))[:4]
            if "pooling" in k and num(r[k["pooling"]]) not in (None, 1):
                continue
            if b and q25 and med and q75 and yr.isdigit() and 1 <= b <= 298:
                per.setdefault(str(int(b)), {})[yr] = (q25 / med, q75 / med)
    except Exception as e:
        print("municipality quartiles not available:", repr(e)[:160])
    try:
        rr = [r for r in rows_csv(get(REG)) if r.get("region") == "Ganzer Kanton Zürich" and num(r.get("Median"))]
        rr.sort(key=lambda r: r["Jahr"])
        last = rr[-CAL_YEARS:]
        canton = (statistics.mean(num(r["Q25"]) / num(r["Median"]) for r in last),
                  statistics.mean(num(r["Q75"]) / num(r["Median"]) for r in last), [r["Jahr"] for r in last])
    except Exception as e:
        print("canton quartiles not available:", repr(e)[:160])
    return per, canton


def main(out_path="data/m2.json"):
    prices = json.load(open("data/zh.json"))["prices"]["etw"]
    new, allv = gwr_sizes()
    med = lambda v: statistics.median(v)
    canton_new = med([x for v in new.values() for x in v])
    city = city_m2()
    cy = sorted(city)[-CAL_YEARS:]
    implied = statistics.mean(city[y][0] / city[y][1] for y in cy)
    print(f"Stadt Zürich: sold flats {implied:.1f} m2 ({cy}), register {med(new['261']):.1f} m2 (for information, not applied)")
    per_q, canton_q = spreads()
    m = {}
    for b, series in prices.items():
        if b == "261":
            m2 = {y: round(v[1]) for y, v in city.items()}
            e = {"k": "city", "s": round(implied), "m2": m2}
        else:
            n = len(new.get(b, []))
            base = med(new[b]) if n >= MIN_N else canton_new
            size = base
            e = {"k": "mun" if n >= MIN_N else "canton", "n": n, "s": round(size),
                 "m2": {y: int(round(v / size, -1)) for y, v in series.items() if v}}
        q = per_q.get(b)
        if q:
            ys = sorted(q)[-CAL_YEARS:]
            e["q"] = [round(statistics.mean(q[y][0] for y in ys), 2), round(statistics.mean(q[y][1] for y in ys), 2)]
            e["qk"] = "mun"
        elif canton_q:
            e["q"] = [round(canton_q[0], 2), round(canton_q[1], 2)]
            e["qk"] = "canton"
        m[b] = e
    out = {"updated": date.today().isoformat(),
           "calib": {"cityImplied": round(implied), "cityRegister": round(med(new["261"])), "valid": VALID,
                     "years": cy, "cantonNew": round(canton_new), "minN": MIN_N, "newFrom": NEW_FROM,
                     "cantonQ": [round(canton_q[0], 2), round(canton_q[1], 2), canton_q[2]] if canton_q else None},
           "source": {"gwr": "Bundesamt für Statistik, Gebäude- und Wohnungsregister (GWR), öffentliche Daten",
                      "city": "Stadt Zürich, Statistik: Verkaufspreise (Median) pro Wohnung und pro m² Wohnungsfläche im Stockwerkeigentum",
                      "prices": "Statistisches Amt Kanton Zürich, Handänderungsstatistik"},
           "m": m}
    s = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    if out_path == "-":
        print("M2JSON " + s)
    else:
        open(out_path, "w").write(s)
    ex = {k: m[k] for k in ("261", "230", "118", "191") if k in m}
    print("examples", json.dumps(ex, ensure_ascii=False)[:1500])
    print("kinds", {k: sum(1 for v in m.values() if v["k"] == k) for k in ("city", "mun", "canton")})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/m2.json")
