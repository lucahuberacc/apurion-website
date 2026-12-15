#!/usr/bin/env python3
"""Inputs for /rendite.html (buy vs rent, financing, return vs risk) -> data/invest.json. Offline, reads data/ only.

vol: yearly price fluctuation per municipality = sd of the yearly log change of the 3-year rolling mean of the official
     median (2010-2025). The rolling mean damps the sampling noise of single medians (few sales); it also damps true
     swings, so this is a rough measure (Annahme). Needs >= 8 yearly changes, else null (page falls back to the canton).
canton: same measure on the market index built from all medians (forecast_model.fe_index).
rate: SNB 10-year and 5-year fixed mortgage rates on new business (data/rates.json).
bench: historical comparison only (no forecast, no recommendation). SNB data portal, year-end values, read 15.12.2026 with
     tools/probe_snb_markets.py via the probe workflow (data.snb.ch is not reachable from the build sandbox):
     SPI total return index (cube capchstocki, GDR) and 10-year Confederation bond yield (cube rendoblim, 10J).
     Bond yearly return approximated as yield(t-1) - 9 x change in yield (duration 9, Annahme)."""
import json, math, os, statistics as st
from forecast_model import fe_index
HERE = os.path.dirname(os.path.abspath(__file__))
D = lambda f: os.path.join(HERE, "data", f)


def vol_of(series, y0=2008, y1=2025):
    v = {int(y): x for y, x in series.items() if x}
    roll = {y: st.mean(v[k] for k in (y - 2, y - 1, y)) for y in range(y0 + 2, y1 + 1) if all(k in v for k in (y - 2, y - 1, y))}
    ch = [math.log(roll[y] / roll[y - 1]) for y in roll if y - 1 in roll]
    if len(ch) < 8:
        return None
    return {"sd": round(st.pstdev(ch), 4), "mean": round(math.exp(st.mean(ch)) - 1, 4), "n": len(ch)}


SPI = {2009: 5626.4, 2010: 5790.62, 2011: 5343.52, 2012: 6290.52, 2013: 7838.0, 2014: 8857.03, 2015: 9093.97, 2016: 8965.7,
       2017: 10751.51, 2018: 9830.06, 2019: 12837.5, 2020: 13327.88, 2021: 16444.52, 2022: 13734.86, 2023: 14571.23, 2024: 15472.33,
       2025: 18219.49}
Y10 = {2009: 1.972, 2010: 1.674, 2011: 0.74, 2012: 0.557, 2013: 1.253, 2014: 0.375, 2015: -0.039, 2016: -0.135, 2017: -0.095,
       2018: -0.154, 2019: -0.456, 2020: -0.525, 2021: -0.127, 2022: 1.565, 2023: 0.656, 2024: 0.317}


def stats(ch):
    return {"mean": round(math.exp(st.mean(ch)) - 1, 4), "sd": round(st.pstdev(ch), 4), "n": len(ch)}


def bench():
    spi = [math.log(SPI[y] / SPI[y - 1]) for y in range(2010, 2026)]
    bond = [math.log(1 + Y10[y - 1] / 100 - 9 * (Y10[y] - Y10[y - 1]) / 100) for y in range(2010, 2025)]
    return {"smi": {**stats(spi), "period": "SPI 2010–2025"}, "bond": {**stats(bond), "period": "10 J., 2010–2024"},
            "src": "SNB-Datenportal: SPI (capchstocki), Rendite Bundesobligationen 10 Jahre (rendoblim); Obligationen-Ertrag als Näherung (Annahme)."}


def main():
    zh = json.load(open(D("zh.json"))); rates = json.load(open(D("rates.json")))
    out = {"m": {}, "canton": {}, "rate": {"fix10": rates["fix10"], "fix5": rates["fix5"], "src": rates["source"]}, "bench": bench()}
    for t in ("etw", "efh"):
        out["canton"][t] = vol_of(fe_index(zh["prices"][t]))
        for b, s in zh["prices"][t].items():
            v = vol_of(s)
            if v:
                out["m"].setdefault(b, {})[t] = v
    json.dump(out, open(D("invest.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    sds = {t: sorted(x[t]["sd"] for x in out["m"].values() if t in x) for t in ("etw", "efh")}
    print("bench", out["bench"])
    print("canton", out["canton"], {t: (len(v), v[len(v) // 2], v[-1]) for t, v in sds.items()})


if __name__ == "__main__":
    main()
