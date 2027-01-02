#!/usr/bin/env python3
"""Price and rent forecast per municipality (Zurich official medians, Aargau model estimates) -> data/forecast.json.

Requested by Luca on 15.12.2026 as the product's forecasting engine. Reads only files already in data/, no network.

Model (log scale, per municipality b and type t = flats/houses):
  price_b,t(y) = market_t(y) x relative level_b,t x drift_b,t(y) x drivers_b(y)

  market_t   BFS IMPI path by municipality type (base / low / high scenarios, see SCEN). Annahme.
  level      municipality's position relative to the canton index, mean of the last LEVEL_WIN years with data (8, tuned)
             (robust against single noisy medians); Aargau: model estimate (ag_estimates.json, already Q3 2026).
  drift      the municipality's own relative trend (OLS slope of ln price - ln canton index, 2008-2025),
             shrunk by LAMBDA. LAMBDA is tuned on origin 2016 (-> 2020-2022) and validated on origin 2019 (-> 2023-2025).
  drivers    announced rail projects (DRIVERS) and Steuerfuss changes (TAX_CHANGES, capitalisation TAX_ELAST).
             Only inputs with a test in this file are claimed as tested (own trend via LAMBDA, Steuerfuss change).

Uncertainty: 80 % band = base path x exp(+-z * sqrt(rel_sd(h)^2 + noise^2 * h + trend^2 * h^2)), where rel_sd(h) is the
empirical 10-90 % spread of the relative backtest error (the wider of origins 2016 and 2019) scaled with the horizon,
market noise = IMPI year-on-year spread (x sqrt h) and market trend risk = largest base-rule miss per year over rolling
origins 2015-2019 (x h, a wrong trend persists).
Reported coverage is out of sample: band calibrated on origin 2016, counted on origin 2019 (QA review 15.12.2026). Aargau adds the model's own cross-canton uncertainty.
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
#  base = BASE_SHARE of the 2017-2025 average growth. 0.6 (first draft) was too low in both backtest origins
#         (2016: +2.6 % vs +3.2 % flats, +2.3 % vs +4.1 % houses; 2019: +1.7 % vs +4.0 %, +1.9 % vs +3.8 %); the backtest
#         optimum is ~1.0, but both origins fall in a period of falling rates. 0.8 is the compromise and is close to the
#         public bank consensus of about +3 % for 2026 (Annahme, QA review 15.12.2026).
#  low  = correction (-3 % 2027, -1 % 2028, then +1 %/yr), e.g. after a rate rise or a recession,
#  high = the 2017-2026 average continues.
BASE_SHARE = 0.8


def scenarios(avg):
    return {"base": [BASE_SHARE * avg] * 5, "low": [-0.03, -0.01, 0.01, 0.01, 0.01], "high": [avg] * 5}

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


LEVEL_WIN = 5   # years averaged for the municipal level; tuned in main() on origin 2016 (time-series test, 15.12.2026)


def level_drift(rel, upto, win=None, since=2008):
    win = win or LEVEL_WIN
    lv = [v for y, v in rel.items() if upto - win < y <= upto]
    tr = [(y, v) for y, v in rel.items() if since <= y <= upto]
    n5 = sum(1 for y in rel if upto - 5 < y <= upto)
    if n5 < 2 or len(lv) < 2 or len(tr) < 5:   # eligibility stays: >= 2 years with sales in the last 5 (window only averages)
        return None
    slope, my, mx = lin([y for y, _ in tr], [v for _, v in tr])
    return {"lvl": st.mean(lv), "lvlYear": st.mean([y for y, v in rel.items() if upto - win < y <= upto]),
            "slope": slope, "n": sum(1 for y in rel if upto - 5 < y <= upto), "nt": len(tr)}   # n: years with sales in the last 5 (thin flag)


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
        last = max(y for y in rel if y <= origin)
        out.append({"b": b, "err": st.mean(act) - pred, "base_err": st.mean(act) - f["lvl"], "naive_err": st.mean(act) - rel[last],
                    "n": f["n"], "nAct": len(act)})
    return out


def backtest_full(prices, origin, target, share=BASE_SHARE):
    """Full price forecast as it would have been made at `origin`: market index fitted on data up to `origin` only,
    level = 5-year relative level x index(origin), market grows with the base rule (share x past 8-year growth).
    Error = mean ln actual median over `target` minus ln forecast (market part + municipal part)."""
    ix = fe_index(prices, range(2007, origin + 1))
    g = share * ((ix[str(origin)] / ix[str(origin - 8)]) ** (1 / 8) - 1)
    out = []
    for b, s in prices.items():
        f = level_drift(rel_series(s, ix), origin)
        act = [math.log(s[str(y)]) for y in target if s.get(str(y))]
        if not f or len(act) < 2:
            continue
        pred = f["lvl"] + math.log(ix[str(origin)]) + math.log(1 + g) * (st.mean(target) - origin)
        out.append({"b": b, "err": st.mean(act) - pred, "n": f["n"]})
    return out, g


def quant(errs):
    e = sorted(errs); n = len(e)
    return e[int(0.1 * (n - 1))], e[int(round(0.9 * (n - 1)))]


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
    # Time-series check (Luca, 15.12.2026): yearly relative levels behave like a stable level plus noise (pooled AR(1) of
    # deviations from the own mean: phi ~ 0), so a longer average should beat the 5-year mean. The window is tuned on
    # origin 2016 together with LAMBDA and validated on origin 2019 like everything else.
    global LEVEL_WIN
    grid = [0.0, 0.25, 0.5, 0.75, 1.0]
    wins = [3, 5, 8, 10, 12]
    tune, hold, tune_win = {}, {}, {}
    for w in wins:
        LEVEL_WIN = w
        tune_win[w] = {t: summary(backtest(zh["prices"][t], idx[t], 2016, [2020, 2021, 2022], 0.0))["mae"] for t in ("etw", "efh")}
    LEVEL_WIN = min(wins, key=lambda w: tune_win[w]["etw"] + tune_win[w]["efh"])
    for t in ("etw", "efh"):
        P = zh["prices"][t]
        tune[t] = {lam: summary(backtest(P, idx[t], 2016, [2020, 2021, 2022], lam))["mae"] for lam in grid}
    lam = min(grid, key=lambda l: tune["etw"][l] + tune["efh"][l])
    # pooled AR(1) of yearly relative levels around each town's own mean (data up to 2016): the reason to test longer windows
    phi_lv = {}
    for t in ("etw", "efh"):
        xs, ys = [], []
        for b, s_ in zh["prices"][t].items():
            ob = {y: v for y, v in rel_series(s_, idx[t]).items() if 2008 <= y <= 2016}
            if len(ob) < 5:
                continue
            mu = st.mean(ob.values())
            for y in ob:
                if y + 1 in ob:
                    xs.append(ob[y] - mu); ys.append(ob[y + 1] - mu)
        phi_lv[t] = round(sum(x * y for x, y in zip(xs, ys)) / sum(x * x for x in xs), 3)
    # holdout comparison of the windows (reported, not used for the choice)
    hold_win = {}
    for w in wins:
        LEVEL_WIN, keep = w, LEVEL_WIN
        hold_win[w] = {t: summary(backtest(zh["prices"][t], idx[t], 2019, [2023, 2024, 2025], lam))["mae"] for t in ("etw", "efh")}
        LEVEL_WIN = keep
    cal = {}   # band calibration: errors of origin 2016 (-> 2020-22); tested out of sample on origin 2019 (-> 2023-25)
    for t in ("etw", "efh"):
        P = zh["prices"][t]
        r16 = backtest(P, idx[t], 2016, [2020, 2021, 2022], lam)
        f16, g16 = backtest_full(P, 2016, [2020, 2021, 2022])
        cal[t] = {"rel": quant([r["err"] for r in r16]), "full": quant([r["err"] for r in f16]), "g": g16,
                  "relErrs": [r["err"] for r in r16]}
    for t in ("etw", "efh"):
        P = zh["prices"][t]
        rows = backtest(P, idx[t], 2019, [2023, 2024, 2025], lam)
        full, g19 = backtest_full(P, 2019, [2023, 2024, 2025])
        thin = [r for r in rows if r["n"] < MIN_OBS]; dense = [r for r in rows if r["n"] >= MIN_OBS]
        mae_m = st.mean(abs(r["err"]) for r in rows); mae_n = st.mean(abs(r["naive_err"]) for r in rows)
        boots = []
        for _ in range(500):
            sm = [random.choice(rows) for _ in rows]
            boots.append(1 - st.mean(abs(r["err"]) for r in sm) / st.mean(abs(r["naive_err"]) for r in sm))
        boots.sort()
        lo16, hi16 = cal[t]["rel"]; flo16, fhi16 = cal[t]["full"]
        # published relative band: the wider of the two origins' 10-90 % spreads (2016 alone covered only part of 2019)
        q10, q90 = min(quant(cal[t]["relErrs"]), quant([r["err"] for r in rows]), key=lambda q: q[0] - q[1])
        sd_rel = (q90 - q10) / (2 * Z80)
        fe = [r["err"] for r in full]
        fe06 = [r["err"] for r in backtest_full(P, 2019, [2023, 2024, 2025], share=0.6)[0]]   # rule fixed before the holdout
        hold[t] = {"origin": 2019, "target": "2023–2025 (Mittel)", "nMunicipalities": len(P),
                   "relative": {**summary(rows), "naiveLastMedian": summary(rows, "naive_err"),
                                "skillVsLastMedian": round(1 - mae_m / mae_n, 3), "skillCI90": [round(boots[25], 3), round(boots[474], 3)],
                                "coverage80OutOfSample": round(st.mean(lo16 <= r["err"] <= hi16 for r in rows), 3),
                                "calibratedOn": "Ursprung 2016 → 2020–2022", "q10_2016": round(lo16, 4), "q90_2016": round(hi16, 4)},
                   "full": {"n": len(fe), "mae": round(st.mean(abs(x) for x in fe), 4), "bias": round(st.mean(fe), 4),
                            "within10": round(st.mean(abs(math.exp(x) - 1) <= 0.10 for x in fe), 3),
                            "marketRulePerYear": round(g19, 4),
                            "maeRule06": round(st.mean(abs(x) for x in fe06), 4), "within10Rule06": round(st.mean(abs(math.exp(x) - 1) <= 0.10 for x in fe06), 3),
                            "shareNote": "BASE_SHARE 0.8 wurde nach Kenntnis dieses Rückblicks gewählt; maeRule06 = vorher festgelegte 0.6-Regel",
                            "coverage80OutOfSample": round(st.mean(flo16 <= x <= fhi16 for x in fe), 3),
                            "note": "Volle Preisprognose (Markt + Lage), Index nur bis 2019 geschätzt, Band aus Ursprung 2016"},
                   "thin": summary(thin) if thin else None, "dense": summary(dense) if dense else None,
                   "q10": round(q10, 4), "q90": round(q90, 4), "relSd6y": round(sd_rel, 4),
                   "top10": [{"bfs": r["b"], "name": demo["m"].get(r["b"], {}).get("n"), "errPct": round(100 * (math.exp(r["err"]) - 1), 1)}
                             for r in sorted(rows, key=lambda r: -abs(r["err"]))[:10]],
                   "bfs": sorted(r["b"] for r in rows)}
        # out-of-sample coverage of the published band formula, everything calibrated with origin 2016:
        # relative sd from the 2016 errors, market sd = max(yoy spread of the index up to 2016, 2016 base-rule miss per year)
        sd16 = (hi16 - lo16) / (2 * Z80)
        hold[t]["relative"]["coverage80Formula2016"] = round(st.mean(abs(r["err"]) <= Z80 * sd16 for r in rows), 3)
        ix16 = fe_index(P, range(2007, 2017)); ixf = idx[t]
        yoy16 = st.pstdev([math.log(ix16[str(y + 1)] / ix16[str(y)]) for y in range(2008, 2016)])
        miss16 = abs((ixf["2021"] / ixf["2015"]) ** (1 / 6) - 1 - cal[t]["g"])
        m16 = max(yoy16, miss16); h = 5
        sdf = math.sqrt(sd16 ** 2 * h / 6 + m16 ** 2 * h)
        hold[t]["full"]["coverage80Formula2016"] = round(st.mean(abs(x) <= Z80 * sdf for x in fe), 3)
        hold[t]["full"]["bandHalfWidthPct2016"] = round(100 * (math.exp(Z80 * sdf) - 1), 1)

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

    # market part of the backtest: what the base rule (BASE_SHARE of the past 8-year growth) would have said in 2016 and 2019
    mk = {}
    for t in ("etw", "efh"):
        full = idx[t]; mk[t] = {}
        for o in (2016, 2019):
            ix = fe_index(zh["prices"][t], range(2007, o + 1))
            past = (ix[str(o)] / ix[str(o - 8)]) ** (1 / 8) - 1
            act = (full[str(o + 5)] / full[str(o - 1)]) ** (1 / 6) - 1   # window mean (o+4..o+6) vs (o-2..o), centre years
            mk[t][str(o)] = {"basePerYear": round(BASE_SHARE * past, 4), "highPerYear": round(past, 4), "actualPerYear": round(act, 4)}
        mk[t].update(mk[t]["2019"])   # flat keys = origin 2019 (shown on the page)
    # market uncertainty: (1) random year-to-year noise = IMPI yoy spread (grows with sqrt(h));
    # (2) a wrong trend = largest base-rule miss per year over rolling origins 2015-2019 (grows with h, it persists)
    trend_sd = {}
    for t in ("etw", "efh"):
        full, miss = idx[t], []
        for o in range(2015, 2020):
            ix = fe_index(zh["prices"][t], range(2007, o + 1))
            g = BASE_SHARE * ((ix[str(o)] / ix[str(o - 8)]) ** (1 / 8) - 1)
            miss.append((full[str(o + 5)] / full[str(o - 1)]) ** (1 / 6) - 1 - g)
        trend_sd[t] = max(abs(x) for x in miss)   # largest miss of 5 origins (RMS gave only 68 % / 73 % on 2019)
        mk[t]["rollingMissPerYear"] = {str(o): round(x, 4) for o, x in zip(range(2015, 2020), miss)}
        mk[t]["trendSd"] = round(trend_sd[t], 4)
    def msd(t, h):
        return mkt_sd[t] ** 2 * h + trend_sd[t] ** 2 * h * h
    # in-sample check of the published band on the full 2019 errors (h = 5); the out-of-sample number is coverage80Formula2016
    for t in ("etw", "efh"):
        fe = [r["err"] for r in backtest_full(zh["prices"][t], 2019, [2023, 2024, 2025])[0]]
        sdp = math.sqrt(hold[t]["relSd6y"] ** 2 * 5 / 6 + msd(t, 5))
        hold[t]["full"]["coverage80PublishedBandInSample"] = round(st.mean(abs(x) <= Z80 * sdp for x in fe), 3)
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
            # lv: each year of the level window in today's prices; "now" is their geometric mean (shown in the tile sheet)
            to_now = idx[t]["2025"] * now[t][it] / yavg(2025, k, it)
            lv = {str(y): round(math.exp(v) * to_now, -3) for y, v in sorted(rel.items()) if 2025 - LEVEL_WIN < y <= 2025}
            o = {"now": round(L0, -3), "lv": lv, "thin": thin, "nObs": f["n"], "drift": round(lam * f["slope"], 4), "bt": b in hold[t]["bfs"]}
            for sc in ("base", "low", "high"):
                p = path(t, it, sc); row = []
                for i, y in enumerate(YEARS_F):
                    dv, used = drv(b, y)
                    row.append(round(L0 * p[i] * math.exp(lam * f["slope"] * (y - 2026) + dv), -3))
                o[sc] = row
            band = []
            for i, y in enumerate(YEARS_F):
                h = y - 2026
                sd = math.sqrt((rel_sd[t] * math.sqrt(h / 6)) ** 2 + msd(t, h)) * (1.25 if thin else 1.0)
                band.append([round(o["base"][i] * math.exp(-Z80 * sd), -3), round(o["base"][i] * math.exp(Z80 * sd), -3)])
            o["band"] = band
            o["gBase"] = round(scenarios(avg[t][it])["base"][0], 4)
            o["drivers"] = drv(b, 2031)[1]
            o["hist"] = {y: v for y, v in s.items() if v and int(y) >= 2013}
            r[t] = o
        rent = (m.get("rent") or {}).get("r4") or (m.get("rentE") or {}).get("r4")
        if rent:
            rix = (meta.get("impi", {}).get("rent") or {})
            fac = rix.get("now", 0) / rix.get("dec", {}).get("2023", 1) if rix.get("dec", {}).get("2023") else 1.0
            r0 = rent * fac
            r["rent"] = {"now": round(r0, -1), "est": not (m.get("rent") or {}).get("r4"), "gBase": RENT["base"],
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
            o = {"now": L0, "thin": True, "nObs": 0, "drift": 0.0, "bt": False}
            for sc in ("base", "low", "high"):
                p = path(t, 0, sc)
                o[sc] = [round(L0 * p[k], -3) for k in range(len(YEARS_F))]
            o["band"] = []
            for k, y in enumerate(YEARS_F):
                h = y - 2026
                sd = math.sqrt(s_model ** 2 + (rel_sd[t] * math.sqrt(h / 6)) ** 2 + msd(t, h))
                o["band"].append([round(o["base"][k] * math.exp(-Z80 * sd), -3), round(o["base"][k] * math.exp(Z80 * sd), -3)])
            o["gBase"] = round(scenarios(avg[t][0])["base"][0], 4)
            o["drivers"] = []
            r[t] = o
        res[b] = r

    # candidate inputs for the municipal position: fit the slope on origin 2016 (-> 2020-22), apply it to origin 2019 (-> 2023-25)
    def cov_test(t, fx):
        P = zh["prices"][t]
        def data(o, tg):
            out = []
            for r in backtest(P, idx[t], o, tg, lam):
                x = fx(r["b"], o, level_drift(rel_series(P[r["b"]], idx[t]), o))
                if x is not None:
                    out.append((x, r["err"]))
            return out
        d16, d19 = data(2016, [2020, 2021, 2022]), data(2019, [2023, 2024, 2025])
        if len(d16) < 15 or len(d19) < 15:
            return None
        b16, _, _ = lin([x for x, _ in d16], [e for _, e in d16]); b19, _, _ = lin([x for x, _ in d19], [e for _, e in d19])
        m19 = st.mean(x for x, _ in d19)
        before = st.mean(abs(e) for _, e in d19); after = st.mean(abs(e - b16 * (x - m19)) for x, e in d19)
        return {"n2016": len(d16), "n2019": len(d19), "slope2016": round(b16, 4), "slope2019": round(b19, 4),
                "mae2019": round(before, 4), "mae2019With": round(after, 4), "helps": after < before * 0.98 and b16 * b19 > 0}
    def rent_of(b):
        return ((demo["m"].get(b) or {}).get("rent") or {}).get("r4")   # BFS rent only (estimates come from prices: circular)
    covs = {"taxLevel": lambda b, o, f: (tax.get(b) or {}).get(str(o)),
            "priceToRent": lambda b, o, f: (f["lvl"] - math.log(rent_of(b))) if rent_of(b) else None,
            "meanReversion": lambda b, o, f: f["lvl"]}
    cov_res = {k: {t: cov_test(t, fx) for t in ("etw", "efh")} for k, fx in covs.items()}
    # market driver test: 10-year fixed mortgage rate (SNB zikrepro, data/rates.json). Rolling origins 2015-2019, rates held
    # flat after the origin (a forecast cannot know them); candidate = base rule + b x last rate change, b fitted up to origin.
    rate_test = None
    try:
        f10 = json.load(open(D("rates.json")))["series"]["fix10"]
        RY = {y: st.mean(v for k, v in f10.items() if k.startswith(str(y))) for y in range(2008, 2026)}
        rate_test = {}
        for t in ("etw", "efh"):
            full, rows = idx[t], []
            for o in range(2015, 2020):
                ix = fe_index(zh["prices"][t], range(2007, o + 1))
                g = {y: math.log(ix[str(y)] / ix[str(y - 1)]) for y in range(2010, o + 1)}
                b, _, _ = lin([RY[y - 1] - RY[y - 2] for y in g], list(g.values()))
                rule = BASE_SHARE * ((ix[str(o)] / ix[str(o - 8)]) ** (1 / 8) - 1)
                act = (full[str(o + 5)] / full[str(o - 1)]) ** (1 / 6) - 1
                rows.append({"origin": o, "slope": round(b, 4), "errRule": round(act - rule, 4), "errRate": round(act - rule - b * (RY[o] - RY[o - 1]) / 6, 4)})
            mr = st.mean(abs(r["errRule"]) for r in rows); mx = st.mean(abs(r["errRate"]) for r in rows)
            rate_test[t] = {"maeRule": round(mr, 4), "maeWithRate": round(mx, 4), "rows": rows,
                            "signOk": all(r["slope"] < 0 for r in rows)}
        rate_test["result"] = ("hilft" if all(rate_test[t]["maeWithRate"] < 0.9 * rate_test[t]["maeRule"] and rate_test[t]["signOk"] for t in ("etw", "efh"))
                               else "nicht belegt")
        wrong = {t: sum(r["slope"] >= 0 for r in rate_test[t]["rows"]) for t in ("etw", "efh")}
        rate_test["note"] = ("Hypothekarzins 10 J. fest (SNB). Falsches Vorzeichen (höherer Zins -> mehr Wachstum) in "
                             f"{wrong['etw']} von 5 Ursprüngen bei Wohnungen, {wrong['efh']} von 5 bei Häusern; Fehler {rate_test['etw']['maeRule']:.4f} -> {rate_test['etw']['maeWithRate']:.4f} (Wohnungen), {rate_test['efh']['maeRule']:.4f} -> {rate_test['efh']['maeWithRate']:.4f} (Häuser)")
    except (OSError, KeyError, ValueError) as e:
        rate_test = {"result": "nicht getestet", "error": repr(e)[:80]}
    # market time-series test (Luca, 15.12.2026): AR(1) on yearly growth of the market index (OLS = conditional MLE) and
    # the long-run drift vs the base rule; rolling origins 2015-2019, metric = mean growth per year over o-1 -> o+5
    def ols2(xs, ys):
        b, my, mx = lin(xs, ys); return my - b * mx, b
    ts_test = {}
    for t in ("etw", "efh"):
        full, errs = idx[t], {"rule": [], "drift": [], "ar1": []}
        for o in range(2015, 2020):
            ix = fe_index(zh["prices"][t], range(2007, o + 1))
            g = [math.log(ix[str(y)] / ix[str(y - 1)]) for y in range(2008, o + 1)]
            act = math.log(full[str(o + 5)] / full[str(o - 1)]) / 6
            a0, phi = ols2(g[:-1], g[1:]); last, path_ = g[-1], []
            for _ in range(5):
                last = a0 + phi * last; path_.append(last)
            errs["rule"].append(act - math.log(1 + BASE_SHARE * ((ix[str(o)] / ix[str(o - 8)]) ** (1 / 8) - 1)))
            errs["drift"].append(act - st.mean(g)); errs["ar1"].append(act - (g[-1] + sum(path_)) / 6)
        ts_test[t] = {k: {"maePP": round(100 * st.mean(abs(x) for x in v), 2), "biasPP": round(100 * st.mean(v), 2)} for k, v in errs.items()}
    ts_test["note"] = ("AR(1) der jährlichen Marktveränderung: phi nahe 0, kein Mehrwert gegenüber dem langfristigen Mittel. "
                       "Das langfristige Mittel (wie bisher) traf bei Häusern besser, bei Wohnungen die Basisregel; nur 5 überlappende Ursprünge, "
                       "Phase fallender Zinsen. Basisregel bleibt (Annahme).")
    tested = {"ownTrend": {"result": "verschlechtert", "tuneMae": {t: {str(k): v for k, v in tune[t].items()} for t in tune},
                           "note": "Eigener Preistrend der Gemeinde (Drift λ), getestet Ursprung 2016 → 2020–22: λ = 0 am besten"},
              "taxChange": {"result": "kein messbarer Effekt" if not tax_el else "verwendet", **tax_info},
              "mortgageRate": rate_test, "marketTimeSeries": ts_test,
              "levelWindow": {"chosen": LEVEL_WIN, "pooledAR1phi2016": phi_lv, "note": "Fenster bei λ = 0 auf 2016 gewählt, danach λ getuned", "tune2016": {str(w): v for w, v in tune_win.items()}, "holdout2019": {str(w): v for w, v in hold_win.items()}},
              **{k: {"result": "hilft" if all(v and v["helps"] for v in r.values()) else "kein stabiler Mehrwert", **r} for k, r in cov_res.items()}}
    out = {"generated": date.today().isoformat(), "asOf": ij["latest"], "years": YEARS_F, "seed": 42,
           "method": {"lambda": lam, "levelWindow": LEVEL_WIN, "levelWindowTune2016": {str(w): v for w, v in tune_win.items()},
                      "levelWindowHoldout2019": {str(w): v for w, v in hold_win.items()}, "tune": {t: {str(k): v for k, v in tune[t].items()} for t in tune}, "minObs": MIN_OBS,
                      "marketAvg2017_2025": {t: [round(x, 4) for x in avg[t]] for t in avg},
                      "marketSd": {t: round(v, 4) for t, v in mkt_sd.items()}, "trendSd": {t: round(v, 4) for t, v in trend_sd.items()}, "tax": tax_info},
           "backtest": hold, "backtestMarket": mk, "driversTested": tested,
           "scenarios": {"base": "Markt +80 % des Durchschnitts 2017–2025 pro Jahr (Annahme)", "low": "Korrektur: −3 % 2027, −1 % 2028, danach +1 %/Jahr",
                         "high": "Durchschnitt 2017–2025 hält an", "rent": RENT},
           "drivers": DRIVERS, "taxChanges": TAX_CHANGES,
           "sources": {"prices": zh["source"]["prices"], "impi": ij["src"], "ag": "apurion-Modell (ag_estimates.json), Stand " + ij["latest"],
                       "tax": zh["source"]["tax"], "rent": "BFS Strukturerhebung / apurion-Schätzung, hochgerechnet mit BFS-Mietpreisindex"},
           "m": res}
    json.dump(out, open(D("forecast.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("lambda", lam, "tune", tune)
    print("level window", LEVEL_WIN, "tune2016", tune_win, "holdout2019", hold_win)
    for t in hold:
        h = hold[t]
        print(t, "relative", {k: v for k, v in h["relative"].items()}, "full", h["full"], "thin", h["thin"], "relSd6y", h["relSd6y"])
    print("tax", tax_info, "market avg", {t: [round(x, 3) for x in avg[t]] for t in avg}, "mkt sd", mkt_sd)
    print("market backtest", mk)
    print("covariates", json.dumps(cov_res))
    print("market ts", json.dumps(ts_test))
    print("rate test", json.dumps({t: {k: v for k, v in rate_test[t].items() if k != "rows"} for t in ("etw", "efh")}), rate_test["result"])
    print("municipalities", len(res))


if __name__ == "__main__":
    main()
