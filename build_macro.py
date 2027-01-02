#!/usr/bin/env python3
"""Market heatmap inputs -> data/macro.json. Official indicators only (SNB, BFS), each with source and data date.

Legal frame: /mnt/project-files/legal/makro-heatmap-rechtsrahmen.md (Legal & Compliance, 15.12.2026): no publisher headlines,
no scraping of media sites; colours only from official indicators; neutral labels ("über / unter langjährigem Mittel").

Rows (yearly values; 'now' = latest sub-annual value where one exists):
  fix10    SNB, 10-year fixed mortgage rate on new business, yearly mean (data/rates.json, cube zikrepro)
  saron    SNB, SARON, December monthly value (cube zimoma; fetched when data.snb.ch is reachable, else kept from the last
           file; first file seeded from tools/probe_snb_markets.py output of 15.12.2026)
  cpi      BFS, Landesindex der Konsumentenpreise, change vs previous year, yearly mean (DAM asset ds-x-05.02-yyc)
  price    Wohneigentum, transaction price index, change vs previous year (SNB data portal, cube plimoincha, EW-TP);
           now = BFS IMPI owner-occupied flats, change vs same quarter a year earlier (data/impi.json)
  rent     Advertised rents index, change vs previous year (SNB cube plimoincha); now = BFS rent index (LIK), yoy
  value    Price to rent: owner-occupied flat price index / advertised rent index, level (2005 = 100)
  vacancy  BFS Leerwohnungsziffer Schweiz and Kanton Zürich, % (DAM asset ds-x-09.03.04-01, 1 June)
  build    BFS neu erstellte Wohnungen Schweiz (DAM asset je-d-09.04.02.03)
Each row: z = (value - mean) / sd over the row's own history (all years shown); the page maps z to five neutral classes.
Usage: python3 build_macro.py   (network: dam-api.bfs.admin.ch; data.snb.ch optional)"""
import io, json, os, re, statistics as st, urllib.parse, urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
D = lambda f: os.path.join(HERE, "data", f)
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
DAM = "https://dam-api.bfs.admin.ch/hub/api/dam/assets"
Y0 = 2005


def get(u, binary=False):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120) as r:
        b = r.read()
    return b if binary else b.decode("utf-8-sig")


def newest(order, title):
    """Newest DAM asset with this order number (searched by title words)."""
    q = urllib.parse.quote(title)
    items = json.loads(get(f"{DAM}?language=de&limit=40&title={q}"))["data"]
    hits = [a for a in items if (a.get("shop") or {}).get("orderNr") == order]
    hits.sort(key=lambda a: (a.get("bfs") or {}).get("embargo") or "", reverse=True)
    if not hits:
        raise RuntimeError("no asset " + order)
    a = hits[0]
    return a["ids"]["damId"], ((a.get("bfs") or {}).get("embargo") or "")[:10]


def cpi():
    aid, emb = newest("ds-x-05.02-yyc", "Landesindex der Konsumentenpreise Veränderungen gegenüber Vorjahr")
    s = get(f"{DAM}/{aid}/master")
    cats = json.loads(re.search(r"var categories = (\[.*?\]);", s, re.S).group(1).replace("'", '"'))
    raw = re.search(r"var data =\s*\[(.*?)\];", s, re.S).group(1)
    vals = [None if x.strip() in ("null", "") else float(x) for x in raw.split(",")]   # JS literals such as .0 or -.3
    rom = {r: i + 1 for i, r in enumerate("I II III IV V VI VII VIII IX X XI XII".split())}
    by = {}
    for c, v in zip(cats, vals):
        m, y = c.split("/")
        if v is not None:
            by.setdefault(int(y), []).append(v)
    yearly = {y: round(st.mean(v), 2) for y, v in by.items() if len(v) == 12}
    m, y = cats[-1].split("/")
    return {"yearly": yearly, "now": vals[-1], "nowLabel": f"{rom[m]:02d}/{y}", "asset": aid, "date": emb}


def vacancy():
    aid, emb = newest("ds-x-09.03.04-01", "Entwicklung der Leerwohnungsziffer")
    d = json.loads(get(f"{DAM}/{aid}/master"))
    out = {}
    for r in d["data"]:
        if r["kanton"] in ("CH", "ZH"):
            out.setdefault(r["kanton"], {})[int(r["year"])] = round(r["value"], 2)
    return {"ch": out["CH"], "zh": out["ZH"], "asset": aid, "date": d.get("dataStatus") or emb}


def dwellings():
    import openpyxl
    aid, emb = newest("je-d-09.04.02.03", "Neu erstellte Gebäude mit Wohnnutzung neu erstellte Wohnungen")
    wb = openpyxl.load_workbook(io.BytesIO(get(f"{DAM}/{aid}/master", True)), read_only=True, data_only=True)
    out = {}
    for r in wb.worksheets[0].iter_rows(values_only=True):
        if len(r) > 7 and isinstance(r[1], int) and 1990 < r[1] < 2100 and isinstance(r[7], (int, float)):
            out[r[1]] = int(r[7])
    return {"yearly": out, "asset": aid, "date": emb}


def snb_saron(prev):
    try:
        import csv
        rows = list(csv.reader(io.StringIO(get("https://data.snb.ch/api/cube/zimoma/data/csv/en")), delimiter=";"))
        h = next(i for i, r in enumerate(rows) if r and r[0] == "Date")
        mon = {r[0]: float(r[2]) for r in rows[h + 1:] if len(r) >= 3 and r[1] == "SARON" and r[2]}
        last = max(mon)
        return {"yearly": {int(k[:4]): round(v, 3) for k, v in mon.items() if k.endswith("-12")}, "now": round(mon[last], 3), "nowLabel": last,
                "monthly": {k: round(v, 3) for k, v in sorted(mon.items()) if k >= "2008-01"}}   # monthly values for #hypothek (past cost of SARON)
    except Exception as e:   # data.snb.ch not reachable (build sandbox): keep the last published values
        print("SARON not fetched:", repr(e)[:80])
        return prev or SARON_SEED


SARON_SEED = {"yearly": {2005: 0.61, 2006: 1.898, 2007: 1.874, 2008: 0.02, 2009: 0.032, 2010: 0.05, 2011: 0.018, 2012: 0.033,
                         2013: 0.089, 2014: 0.003, 2015: -0.721, 2016: -0.732, 2017: -0.746, 2018: -0.731, 2019: -0.659,
                         2020: -0.726, 2021: -0.685, 2022: 0.942, 2023: 1.695, 2024: 0.451, 2025: -0.079},
              "now": -0.041, "nowLabel": "2026-11"}


def yoy(ix):
    ys = sorted(ix)
    return {y: round(100 * (ix[y] / ix[p] - 1), 2) for p, y in zip(ys, ys[1:])}


def row(id_, yearly, now=None, now_label=None, unit="%", src="", date_=""):
    ys = {y: v for y, v in yearly.items() if y >= Y0}
    vals = list(ys.values())
    mu, sd = st.mean(vals), (st.pstdev(vals) or 1)
    z = {str(y): round((v - mu) / sd, 2) for y, v in ys.items()}
    r = {"id": id_, "unit": unit, "values": {str(y): v for y, v in ys.items()}, "z": z, "mean": round(mu, 2),
         "from": min(ys), "src": src, "date": date_}
    if now is None:                      # no sub-annual value: 'now' is the latest yearly value
        now, now_label = vals[-1], str(max(ys))
    if now is not None:
        r.update({"now": now, "nowLabel": now_label, "zNow": round((now - mu) / sd, 2)})
    return r


def main():
    rates = json.load(open(D("rates.json"))); impi = json.load(open(D("impi.json")))
    prev = {}
    try:
        prev = {r["id"]: r for r in json.load(open(D("macro.json")))["rows"]}
    except (OSError, ValueError, KeyError):
        pass
    f10 = rates["series"]["fix10"]; by = {}
    for k, v in f10.items():
        by.setdefault(int(k[:4]), []).append(v)
    rows = [row("fix10", {y: round(st.mean(v), 2) for y, v in by.items() if len(v) == 12}, rates["fix10"]["rate"], rates["fix10"]["month"],
                src="SNB, Zinssätze neuer Hypotheken, Festhypothek 10 Jahre (zikrepro)", date_=rates["fix10"]["month"])]
    sar_prev = prev.get("saron")
    sar = snb_saron({"yearly": {int(y): v for y, v in sar_prev["values"].items()}, "now": sar_prev.get("now"), "nowLabel": sar_prev.get("nowLabel"), "monthly": sar_prev.get("monthly")} if sar_prev else None)
    if sar:
        rows.append(row("saron", sar["yearly"], sar.get("now"), sar.get("nowLabel"), src="SNB, SARON (zimoma)", date_=sar.get("nowLabel") or ""))
        if sar.get("monthly"):
            rows[-1]["monthly"] = sar["monthly"]
    c = cpi()
    rows.append(row("cpi", c["yearly"], c["now"], c["nowLabel"], src=f"BFS, Landesindex der Konsumentenpreise (Asset {c['asset']})", date_=c["date"]))
    pi = {int(k): v for k, v in rates["priceIdx"]["EW-TP"].items()}; ri = {int(k): v for k, v in rates["rentIdx"].items()}
    q = impi["q"]; ks = list(q); last = ks[-1]; ya = ks[-5]
    imp_now = round(100 * (q[last]["egw"][0] / q[ya]["egw"][0] - 1), 2)
    rows.append(row("price", yoy(pi), imp_now, last, src="SNB-Datenportal, Transaktionspreisindex Eigentumswohnungen (plimoincha); aktuell: BFS IMPI Eigentumswohnungen", date_=impi["latest"]))
    mpi = impi.get("mpi") or {}
    mk = sorted(k for k in mpi if k <= date.today().isoformat()[:7]); mnow = round(100 * (mpi[mk[-1]] / mpi[mk[-13]] - 1), 2) if len(mk) > 13 else None   # quarterly index, carried monthly
    rows.append(row("rent", yoy(ri), mnow, mk[-1] if mk else None, src="SNB-Datenportal, Angebotsmietpreisindex (plimoincha); aktuell: BFS Mietpreisindex (Bestand)", date_=mk[-1] if mk else ""))
    ys = sorted(set(pi) & set(ri))
    rows.append(row("value", {y: round(100 * (pi[y] / ri[y]) / (pi[ys[0]] / ri[ys[0]]), 1) for y in ys}, unit="idx",
                    src="apurion aus SNB-Daten: Preisindex Eigentumswohnungen ÷ Angebotsmietpreisindex, 2005 = 100", date_=str(ys[-1])))
    v = vacancy()
    rows.append(row("vacCH", v["ch"], src=f"BFS, Leerwohnungsziffer Schweiz, Stichtag 1. Juni (Asset {v['asset']})", date_=v["date"]))
    rows.append(row("vacZH", v["zh"], src=f"BFS, Leerwohnungsziffer Kanton Zürich (Asset {v['asset']})", date_=v["date"]))
    dw = dwellings()
    rows.append(row("build", dw["yearly"], unit="n", src=f"BFS, Bau- und Wohnbaustatistik, neu erstellte Wohnungen (Asset {dw['asset']})", date_=dw["date"]))
    out = {"generated": date.today().isoformat(), "rows": rows,
           "links": [{"label": "KOF Konjunkturbarometer", "url": "https://kof.ethz.ch/prognosen-indikatoren/indikatoren/kof-konjunkturbarometer.html"},
                     {"label": "UBS Swiss Real Estate Bubble Index", "url": "https://www.ubs.com/ch/de/services/guide/mortgages-and-financing/articles/real-estate-market-and-prices.html"},
                     {"label": "SNB Finanzstabilitätsbericht", "url": "https://www.snb.ch/de/publications/financial-stability-report"}]}
    json.dump(out, open(D("macro.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    for r in rows:
        print(r["id"], r["from"], "last", list(r["values"].items())[-1], "now", r.get("now"), r.get("nowLabel"), "zNow", r.get("zNow"), "zLast", list(r["z"].values())[-1])


if __name__ == "__main__":
    main()
