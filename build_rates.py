#!/usr/bin/env python3
"""Mortgage rates for new business, Swiss National Bank data portal, cube 'zikrepro' (mean value over all banks).
-> data/rates.json {fix10: {month, rate}, fix5, saron, series: {fix10: {YYYY-MM: rate}}}. Keeps the previous file on failure."""
import csv, io, json, os, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "data", "rates.json")
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120) as r:
        return r.read().decode("utf-8-sig")
def walk(items, path=()):
    for it in items:
        yield it, path
        yield from walk(it.get("dimensionItems", []), path + (it["name"],))
def main():
    dims = json.loads(get("https://data.snb.ch/api/cube/zikrepro/dimensions/en"))["dimensions"]
    d1 = next(d for d in dims if d["id"] == "D1")
    codes = {}
    for it, path in walk(d1["dimensionItems"]):
        if "Maturity, in years" in path and "With fixed interest rates" in path and "Mortgages" in path and it["name"] in ("5", "10"):
            codes["fix" + it["name"]] = it["id"]
        if "Mortgages" in path and it["name"] == "Variable mortgages":
            codes["variable"] = it["id"]
    print("codes", codes)
    rows = list(csv.reader(io.StringIO(get("https://data.snb.ch/api/cube/zikrepro/data/csv/en")), delimiter=";"))
    hdr = next(i for i, r in enumerate(rows) if r[:2] == ["Date", "D0"])
    inv = {v: k for k, v in codes.items()}; series = {k: {} for k in codes}
    # D0: M = mean, 05Q = median, 025Q / 075Q = quartiles over the reporting bank offices (published rates, unweighted)
    QK = {"05Q": "med", "025Q": "q25", "075Q": "q75"}; qs = {k: {q: {} for q in QK.values()} for k in codes}
    for r in rows[hdr + 1:]:
        if len(r) >= 4 and r[2] in inv and r[3]:
            if r[1] == "M": series[inv[r[2]]][r[0]] = round(float(r[3]), 3)
            elif r[1] in QK: qs[inv[r[2]]][QK[r[1]]][r[0]] = round(float(r[3]), 3)
    out = {"source": "Swiss National Bank, data portal, cube zikrepro – published interest rates for new mortgages (list rates at month end, survey ZISA_B), mean, median and quartiles over reporting bank offices",
           "url": "https://data.snb.ch/en/topics/ziredev/cube/zikrepro"}
    for k, s in series.items():
        if s:
            m = max(s); out[k] = {"month": m, "rate": s[m]}
    out["series"] = {"fix10": {m: v for m, v in sorted(series.get("fix10", {}).items()) if m >= "2008-01"}}
    # median and quartiles: latest median per product, full monthly series for the 10-year fixed rate
    out["med"] = {k: {"month": max(q["med"]), "rate": q["med"][max(q["med"])]} for k, q in qs.items() if q["med"]}
    out["q"] = {"fix10": {n: {m: v for m, v in sorted(d.items()) if m >= "2008-01"} for n, d in qs.get("fix10", {}).items()}}
    print("median", out["med"])
    # Swiss rent index (advertised rents for rental housing, Wüest Partner, via SNB cube plimoincha), yearly
    try:
        rr = list(csv.reader(io.StringIO(get("https://data.snb.ch/api/cube/plimoincha/data/csv/en")), delimiter=";"))
        h2 = next(i for i, r in enumerate(rr) if r[:2] == ["Date", "D0"])
        out["rentIdx"] = {r[0]: round(float(r[3]), 2) for r in rr[h2 + 1:] if len(r) >= 4 and r[1] == "MW" and r[2] == "AP" and r[3] and r[0] >= "2005"}
        out["rentSrc"] = "Swiss National Bank, cube plimoincha – rents of rental housing units (advertised rents, Wüest Partner)"
        combos = sorted({(r[1], r[2]) for r in rr[h2 + 1:] if len(r) >= 4})
        print("plimoincha series", combos)
        hdr = [r for r in rr[:h2] if r]
        print("plimoincha header", hdr[:40])
        out["priceIdx"] = {f"{a}-{b}": {r[0]: round(float(r[3]), 2) for r in rr[h2 + 1:] if len(r) >= 4 and r[1] == a and r[2] == b and r[3] and r[0] >= "2005"} for a, b in combos}
        print("rent index", list(out["rentIdx"].items())[-3:])
    except Exception as e:
        print("rent index failed", repr(e)[:100])
    if "fix10" not in out:
        raise SystemExit("no 10-year rate found")
    print({k: out[k] for k in codes if k in out})
    json.dump(out, open(OUT, "w"), separators=(",", ":"))
if __name__ == "__main__":
    main()
