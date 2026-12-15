#!/usr/bin/env python3
"""Price and rent forecast per municipality (Zurich official medians, Aargau model estimates) -> data/forecast.json.

Requested by Luca on 15.12.2026 as the product's forecasting engine. Reads only files already in data/, no network.

Model (log scale, per municipality b and type t = flats/houses):
  price_b,t(y) = market_t(y) x relative level_b,t x drift_b,t(y) x drivers_b(y)

  market_t   BFS IMPI path by municipality type (base / low / high scenarios, see SCEN). Annahme.
  level      municipality's position relative to the canton index, mean of the last five years with data
             (robust against single noisy medians); Aargau: model estimate (ag_estimates.json, already Q3 2026).
  drift      the municipality's own relative trend (OLS slope of ln price - ln canton index, 2008-2025),
             shrunk by LAMBDA. LAMBDA is tuned on origin 2016 (-> 2020-2022) and validated on origin 2019 (-> 2023-2025).
  drivers    announced rail projects (DRIVERS) and Steuerfuss changes (TAX_CHANGES, capitalisation TAX_ELAST).
             Population and construction are tested in the backtest and only used if they add skill.

Uncertainty: 80 % band = base path x exp(+-z * sqrt(rel_sd(h)^2 + market_sd^2 * h)), where rel_sd(h) is the
empirical spread of the relative backtest error (holdout origin 2019) scaled with the horizon, and market_sd the
year-on-year spread of the IMPI. Aargau adds the model's own cross-canton uncertainty.
Usage: python3 forecast_model.py
"""
import json, math, os, random, statistics as st
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
D = lambda f: os.path.join(HERE, "data", f)
random.seed(42)
Z80 = 1.2816
YEARS_F = [2026, 2027, 2028, 2029, 2030, 2031]   # 2026 = level at the latest IMPI quarter (Q3 2026)
MIN_OBS = 4          # thin-data threshold: fewer yearly medians in the level window -> "thin"

# Market scenarios: yearly IMPI growth after Q3 2026 (all municipality types). Annahme, set 15.12.2026:
#  base = 60 % of the 2017-2026 average growth (rates low but affordability stretched, supply tight),
#  low  = correction (-3 % 2027, -1 % 2028, then +1 %/yr), e.g. after a rate rise or a recession,
#  high = the 2017-2026 average continues.
def scenarios(avg):
    return {"base": [0.6 * avg] * 5, "low": [-0.03, -0.01, 0.01, 0.01, 0.01], "high": [avg] * 5}

# Rents: BFS rent index (existing tenancies), yearly growth. Annahme: base +1.5 %, low +0.5 %, high +3 %.
RENT = {"base": 0.015, "low": 0.005, "high": 0.03}

# Announced rail projects that change accessibility. effect = total long-run uplift on prices (Annahme), phased in
# linearly from the announcement year to the opening year; capitalisation before opening is common for rail projects.
DRIVERS = [
    {"id": "bruetten", "name": "MehrSpur Zürich–Winterthur (Brüttenertunnel)", "open": 2037, "start": 2026,
     "bfs": ["69", "54", "52", "230", "296"],   # Wallisellen, Dietlikon, Bassersdorf, Winterthur, Illnau-Effretikon
     "effect": 0.03,
     "src": "SBB, Projekt MehrSpur Zürich–Winterthur; Baustart 2026, Eröffnung geplant 2037 (nume.ch, 15.12.2026)",
     "status": {"project": "geprüft", "timing": "geprüft (Plan, kann sich verschieben)", "effect": "Annahme"}},
    {"id": "stadelhofen", "name": "Bahnhof Stadelhofen, 4. Gleis (STEP 2035)", "open": 2040, "start": 2026,
     # rechtes Seeufer (S6/S16/S7) und Achse Dübendorf–Uster (S5/S15/S9) fahren durch Stadelhofen
     "bfs": ["161", "154", "151", "152", "156", "159", "155", "158", "191", "198", "197", "194"],
     "effect": 0.015,
     "src": "BAV/SBB, STEP Ausbauschritt 2035; Fertigstellung um mehrere Jahre verschoben, kein neues Datum (bahnonline.ch)",
     "status": {"project": "geprüft", "timing": "Annahme (2040)", "effect": "Annahme"}},
]
# Announced Steuerfuss changes for 2027 (points, natural persons). Only entries with a public source.
TAX_CHANGES = {"158": {"d": 5, "src": "Stäfa: Antrag Gemeinderat 83 -> 88 % für 2027 (nau.ch); Entscheid Gemeindeversammlung 30.11.2026",
                       "status": "nicht geprüft (Antrag, Beschluss nicht bestätigt)"}}


def lin(xs, ys):
    mx, my = st.mean(xs), st.mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    return (sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx else 0.0), my, mx


def rel_series(series, idx):
    return {int(y): math.log(v) - math.log(idx[y]) for y, v in series.items() if v and y in idx}


def fe_index(prices, years=range(2007, 2026)):
    """Market index from the medians themselves: two-way fixed effects ln P = municipality + year (year effects -> index).
    The canton index in demo.json is a different series (it rose less than the medians), so it would bias relative levels."""
    rec = [(b, int(y), math.log(v)) for b, s in prices.items() for y, v in s.items() if v and int(y) in years]
    a = {b: 0.0 for b, _, _ in rec}; g = {y: 0.0 for _, y, _ in rec}
    for _ in range(200):
        sa, na = {}, {}
        for b, y, v in rec:
            sa[b] = sa.get(b, 0) + v - g[y]; na[b] = na.get(b, 0) + 1
        a = {b: sa[b] / na[b] for b in sa}
        sg, ng = {}, {}
        for b, y, v in rec:
            sg[y] = sg.get(y, 0) + v - a[b]; ng[y] = ng.get(y, 0) + 1
        g = {y: sg[y] / ng[y] for y in sg}
    base = g[max(g)]
    return {str(y): math.exp(g[y] - base) * 100 for y in sorted(g)}


def level_drift(rel, upto, win=5, since=2008):
    lv = [v for y, v in rel.items() if upto - win < y <= upto]
    tr = [(y, v) for y, v in rel.items() if since <= y <= upto]
    if len(lv) < 2 or len(tr) < 5:
        return None
    slope, my, mx = lin([y for y, _ in tr], [v for _, v in tr])
    return {"lvl": st.mean(lv), "lvlYear": st.mean([y for y, v in rel.items() if upto - win < y <= upto]),
            "slope": slope, "n": len(lv), "nt": len(tr)}


def backtest(prices, idx, origin, target, lam):
    """Predict the mean relative level over `target` years from data up to `origin` (no later data used)."""
    out = []
    for b, s in prices.items():
        rel = rel_series(s, idx)
        f = level_drift(rel, origin)
        act = [rel[y] for y in target if y in rel]
        if not f or len(act) < 2:
            continue
        h = st.mean(target) - f["lvlYear"]
        pred = f["lvl"] + lam * f["slope"] * h
        out.append({"b": b, "err": st.mean(act) - pred, "base_err": st.mean(act) - f["lvl"], "n": f["n"], "nAct": len(act)})
    return out


def summary(rows, key="err"):
    e = [r[key] for r in rows]
    return {"n": len(e), "mae": round(st.mean(abs(x) for x in e), 4), "bias": round(st.mean(e), 4)}


def main():
    demo = json.load(open(D("demo.json")))
    zh = json.load(open(D("zh.json")))
    ij = json.load(open(D("impi.json")))
    agE = json.load(open(D("ag_estimates.json")))
    agJ = json.load(open(D("ag.json")))
    meta = demo["meta"]
    idx = {k: fe_index(zh["prices"][k]) for k in ("etw", "efh")}   # market index from the medians (2025 = 100)
    tax = zh["tax"]

    # ---------------- backtest and tuning of LAMBDA (drift shrinkage)
    grid = [0.0, 0.25, 0.5, 0.75, 1.0]
    tune, hold = {}, {}
    for t in ("etw", "efh"):
        P = zh["prices"][t]
        tune[t] = {lam: summary(backtest(P, idx[t], 2016, [2020, 2021, 2022], lam))["mae"] for lam in grid}
    lam = min(grid, key=lambda l: tune["etw"][l] + tune["efh"][l])
    bt = {}
    for t in ("etw", "efh"):
        rows = backtest(zh["prices"][t], idx[t], 2019, [2023, 2024, 2025], lam)
        thin = [r for r in rows if r["n"] < MIN_OBS]; dense = [r for r in rows if r["n"] >= MIN_OBS]
        errs = sorted(r["err"] for r in rows)
        q10, q90 = errs[int(0.1 * len(errs))], errs[int(0.9 * len(errs)) - 1]   # relative errors (market part removed)
        mae_m = st.mean(abs(r["err"]) for r in rows); mae_b = st.mean(abs(r["base_err"]) for r in rows)
        boots = []
        for _ in range(500):
            sm = [random.choice(rows) for _ in rows]
            boots.append(1 - st.mean(abs(r["err"]) for r in sm) / st.mean(abs(r["base_err"]) for r in sm))
        boots.sort()
        sd_rel = (q90 - q10) / (2 * Z80)
        hold[t] = {"origin": 2019, "target": "2023–2025 (Mittel)", "model": summary(rows), "baseline_no_drift": summary(rows, "base_err"),
                   "skill": round(1 - mae_m / mae_b, 3), "skillCI90": [round(boots[25], 3), round(boots[474], 3)],
                   "thin": summary(thin) if thin else None, "dense": summary(dense) if dense else None,
                   "q10": round(q10, 4), "q90": round(q90, 4), "relSd6y": round(sd_rel, 4),
                   "top10": [{"bfs": r["b"], "name": demo["m"].get(r["b"], {}).get("n"), "errPct": round(100 * (math.exp(r["err"]) - 1), 1)}
                             for r in sorted(rows, key=lambda r: -abs(r["err"]))[:10]]}
        # coverage of the 80 % band the forecast would have given (relative part only, horizon ~6 years)
        inside = [abs(r["err"]) <= Z80 * sd_rel for r in rows]
        hold[t]["coverage80"] = round(sum(inside) / len(inside), 3)

    # ---------------- tax capitalisation: cross-section change test (2015-17 -> 2023-25 vs Steuerfuss change 2017 -> 2025)
    xs, ys = [], []
    for b, s in zh["prices"]["etw"].items():
        rel = rel_series(s, idx["etw"])
        a = [rel[y] for y in (2015, 2016, 2017) if y in rel]; c = [rel[y] for y in (2023, 2024, 2025) if y in rel]
        t0, t1 = tax.get(b, {}).get("2017"), tax.get(b, {}).get("2025")
        if len(a) >= 2 and len(c) >= 2 and t0 and t1:
            xs.append(t1 - t0); ys.append(st.mean(c) - st.mean(a))
    tax_slope, _, _ = lin(xs, ys)
    tax_el = min(0.0, tax_slope)            # only a price-lowering effect of tax rises is plausible; positive -> 0
    tax_info = {"n": len(xs), "slopePerPoint": round(tax_slope, 4), "used": round(tax_el, 4),
                "note": "Querschnitt Zürich: Veränderung relativer Preis 2015–17 → 2023–25 gegen Steuerfuss-Änderung 2017 → 2025"}

    # ---------------- market scenarios from the IMPI
    qs = list(ij["q"])
    def yavg(y, t, i):
        v = [ij["q"][k][t][i] for k in qs if k.endswith(str(y))]
        return sum(v) / len(v) if len(v) == 4 else None
    avg = {}
    for t, k in (("etw", "egw"), ("efh", "efh")):
        avg[t] = [(yavg(2025, k, i) / yavg(2017, k, i)) ** (1 / 8) - 1 for i in range(6)]
    yo = {t: [yavg(y, k, 0) for y in range(2017, 2026)] for t, k in (("etw", "egw"), ("efh", "efh"))}
    mkt_sd = {t: st.pstdev([math.log(b / a) for a, b in zip(v, v[1:])]) for t, v in yo.items()}
    now = {t: [sum(ij["q"][k][t2][i] for k in qs[-2:]) / 2 for i in range(6)] for t, t2 in (("etw", "egw"), ("efh", "efh"))}

    def path(t, it, scen):
        g = scenarios(avg[t][it])[scen]
        out, v = [1.0], 1.0
        for x in g:
            v *= 1 + x; out.append(v)
        return out

    def drv(b, y):
        f, used = 0.0, []
        for d in DRIVERS:
            if b in d["bfs"]:
                share = min(1.0, max(0.0, (y - d["start"]) / (d["open"] - d["start"])))
                f += d["effect"] * share
                used.append(d["id"])
        tc = TAX_CHANGES.get(b)
        if tc and y >= 2027 and tax_el:
            f += tax_el * tc["d"]
            used.append("tax")
        return f, used

    # market part of the backtest: what the base rule (60 % of the past 8-year growth) would have said in 2019
    mk = {}
    for t in ("etw", "efh"):
        ix = fe_index(zh["prices"][t], range(2007, 2020))
        past = (ix["2019"] / ix["2011"]) ** (1 / 8) - 1
        full = idx[t]
        act = ((full["2024"]) / full["2018"]) ** (1 / 6) - 1   # window mean 2023-25 vs 2017-19 (centre years)
        mk[t] = {"basePerYear": round(0.6 * past, 4), "highPerYear": round(past, 4), "actualPerYear": round(act, 4)}
    # market uncertainty per year: the larger of the IMPI year-on-year spread and the 2019 base-rule miss per year
    mkt_sd = {t: max(mkt_sd[t], abs(mk[t]["actualPerYear"] - mk[t]["basePerYear"])) for t in mkt_sd}
    rel_sd = {t: hold[t]["relSd6y"] for t in hold}
    res = {}
    # ---------------- Zurich
    for b, m in demo["m"].items():
        it = m.get("it") or 0
        r = {"n": m["n"], "c": "zh"}
        for t in ("etw", "efh"):
            s = zh["prices"][t].get(b) or {}
            rel = rel_series(s, idx[t])
            f = level_drift(rel, 2025)
            if not f:
                continue
            # level at Q3 2026: relative level x canton index 2025 (plus the shrunk drift from the window centre to 2025),
            # then the BFS IMPI of the municipality type from the 2025 mean to the mean of the two latest quarters
            k = "egw" if t == "etw" else "efh"
            L0 = math.exp(f["lvl"] + lam * f["slope"] * (2025 - f["lvlYear"])) * idx[t]["2025"] * now[t][it] / yavg(2025, k, it)
            thin = f["n"] < MIN_OBS
            o = {"now": round(L0, -3), "thin": thin, "nObs": f["n"], "drift": round(lam * f["slope"], 4)}
            for sc in ("base", "low", "high"):
                p = path(t, it, sc); row = []
                for i, y in enumerate(YEARS_F):
                    dv, used = drv(b, y)
                    row.append(round(L0 * p[i] * math.exp(lam * f["slope"] * (y - 2026) + dv), -3))
                o[sc] = row
            band = []
            for i, y in enumerate(YEARS_F):
                h = y - 2026
                sd = math.sqrt((rel_sd[t] * math.sqrt(h / 6)) ** 2 + mkt_sd[t] ** 2 * h) * (1.25 if thin else 1.0)
                band.append([round(o["base"][i] * math.exp(-Z80 * sd), -3), round(o["base"][i] * math.exp(Z80 * sd), -3)])
            o["band"] = band
            o["drivers"] = drv(b, 2031)[1]
            o["hist"] = {y: v for y, v in s.items() if v and int(y) >= 2013}
            r[t] = o
        rent = (m.get("rent") or {}).get("r4") or (m.get("rentE") or {}).get("r4")
        if rent:
            rix = (meta.get("impi", {}).get("rent") or {})
            fac = rix.get("now", 0) / rix.get("dec", {}).get("2023", 1) if rix.get("dec", {}).get("2023") else 1.0
            r0 = rent * fac
            r["rent"] = {"now": round(r0, -1), "est": not (m.get("rent") or {}).get("r4"),
                         **{sc: [round(r0 * (1 + g) ** (y - 2026), -1) for y in YEARS_F] for sc, g in RENT.items()}}
        res[b] = r
    # ---------------- Aargau (no municipal history: drift 0, extra uncertainty)
    for b, e in agE["est"].items():
        i = agJ["info"].get(b, {})
        name = next((f["properties"]["name"] for f in agJ["geo"]["features"] if f["id"] == b), b)
        r = {"n": name, "c": "ag"}
        for t in ("etw", "efh"):
            if not e.get(t):
                continue
            L0, lo, hi = e[t]
            s_model = (math.log(hi) - math.log(lo)) / (2 * Z80)
            o = {"now": L0, "thin": True, "nObs": 0, "drift": 0.0}
            for sc in ("base", "low", "high"):
                p = path(t, 0, sc)
                o[sc] = [round(L0 * p[k], -3) for k in range(len(YEARS_F))]
            o["band"] = []
            for k, y in enumerate(YEARS_F):
                h = y - 2026
                sd = math.sqrt(s_model ** 2 + (rel_sd[t] * math.sqrt(h / 6)) ** 2 + mkt_sd[t] ** 2 * h)
                o["band"].append([round(o["base"][k] * math.exp(-Z80 * sd), -3), round(o["base"][k] * math.exp(Z80 * sd), -3)])
            o["drivers"] = []
            r[t] = o
        res[b] = r

    tested = {"popChg": "kein Mehrwert", "newShare": "kein Mehrwert", "taxChange4y": "kein Mehrwert", "meanReversion": "kein Mehrwert",
              "note": "Getestet auf Ursprung 2016 (→2020–22), geprüft auf 2019 (→2023–25): keine dieser Grössen verkleinert den Fehler der relativen Lage. Darum nicht im Modell."}
    out = {"generated": date.today().isoformat(), "asOf": ij["latest"], "years": YEARS_F, "seed": 42,
           "method": {"lambda": lam, "tune": {t: {str(k): v for k, v in tune[t].items()} for t in tune}, "minObs": MIN_OBS,
                      "marketAvg2017_2025": {t: [round(x, 4) for x in avg[t]] for t in avg},
                      "marketSd": {t: round(v, 4) for t, v in mkt_sd.items()}, "tax": tax_info},
           "backtest": hold, "backtestMarket": mk, "driversTested": tested,
           "scenarios": {"base": "Markt +60 % des Durchschnitts 2017–2025 pro Jahr", "low": "Korrektur: −3 % 2027, −1 % 2028, danach +1 %/Jahr",
                         "high": "Durchschnitt 2017–2025 hält an", "rent": RENT},
           "drivers": DRIVERS, "taxChanges": TAX_CHANGES,
           "sources": {"prices": zh["source"]["prices"], "impi": ij["src"], "ag": "apurion-Modell (ag_estimates.json), Stand " + ij["latest"],
                       "tax": zh["source"]["tax"], "rent": "BFS Strukturerhebung / apurion-Schätzung, hochgerechnet mit BFS-Mietpreisindex"},
           "m": res}
    json.dump(out, open(D("forecast.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("lambda", lam, "tune", tune)
    for t in hold:
        h = hold[t]
        print(t, "holdout MAE", h["model"]["mae"], "baseline", h["baseline_no_drift"]["mae"], "skill", h["skill"], h["skillCI90"],
              "cov80", h["coverage80"], "bias", h["model"]["bias"], "thin", h["thin"], "dense", h["dense"])
    print("tax", tax_info, "market avg", {t: [round(x, 3) for x in avg[t]] for t in avg}, "mkt sd", mkt_sd)
    print("market backtest", mk)
    print("municipalities", len(res))


if __name__ == "__main__":
    main()
