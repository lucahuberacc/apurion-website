#!/usr/bin/env python3
"""Yield of 10-year Swiss Confederation bonds, as a timely pointer next to the SNB mortgage statistic (which appears ~6 weeks late).

Sources (both Swiss National Bank, open use with source; no commercial use without permission):
  - data portal cube rendeiduebd (spot rate, CHF Confederation, 10 years, daily values, published monthly)
  - snb.ch "Aktuelle Zinssätze und Devisenkurse" (same spot rate, published every business day)
Values from the daily page are kept in data/bund.json, so the series stays complete between monthly cube updates.
Spread: monthly SNB mean rate of new 10-year fixed mortgages (data/rates.json, cube zikrepro) minus the monthly mean bond
yield, over the last 24 months with both values (min / mean / max) – shown as a rule of thumb, not as a forecast.
-> data/bund.json. Keeps the previous file when a source fails."""
import csv, io, json, os, re, statistics, urllib.request
from datetime import date, timedelta
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "data", "bund.json")
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
CUBE = "https://data.snb.ch/api/cube/rendeiduebd/data/csv/en?dimSel=D0(CHF),D1(10J)&fromDate={}"
PAGE = "https://www.snb.ch/de/srv/current_interest_exchange_rates"
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90) as r:
        return r.read().decode("utf-8-sig", "replace")
def main():
    old = json.load(open(OUT)) if os.path.exists(OUT) else {"daily": {}}
    daily = dict(old.get("daily", {}))
    start = (date.today() - timedelta(days=800)).isoformat()
    try:
        rows = list(csv.reader(io.StringIO(get(CUBE.format(start))), delimiter=";"))
        n = 0
        for r in rows:
            if len(r) == 4 and re.match(r"\d{4}-\d{2}-\d{2}$", r[0]) and r[1] == "CHF" and r[2] == "10J" and r[3]:
                daily[r[0]] = round(float(r[3]), 3); n += 1
        print("cube rows", n)
        if n < 100: raise SystemExit("cube returned too few rows")
    except Exception as e:
        print("cube failed:", repr(e)[:160])
    page = None
    try:
        txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", get(PAGE)))
        m = re.search(r"Bundesobligationen Eidgenossenschaft\s+(-?\d+,\d+)\s*%\s+(\d{2})\.(\d{2})\.(\d{4})", txt)
        if m:
            d = f"{m.group(4)}-{m.group(3)}-{m.group(2)}"; y = float(m.group(1).replace(",", "."))
            if abs(y) < 6 and date.fromisoformat(d) > date.today() - timedelta(days=10):
                daily[d] = round(y, 3); page = d
        if not m:
            print("::warning::snb.ch page: pattern for the 10-year Confederation bond yield not found (page changed?) - only the monthly cube is used")
        print("page", page, daily.get(page))
    except Exception as e:
        print("page failed:", repr(e)[:160])
    # monthly mean yield since 2008 for the time-series chart (kept from the previous file if the long download fails)
    monthly = dict(old.get("monthly", {}))
    try:
        acc = {}
        for r in csv.reader(io.StringIO(get(CUBE.format("2008-01-01"))), delimiter=";"):
            if len(r) == 4 and re.match(r"\d{4}-\d{2}-\d{2}$", r[0]) and r[1] == "CHF" and r[2] == "10J" and r[3]:
                acc.setdefault(r[0][:7], []).append(float(r[3]))
        if len(acc) > 100: monthly.update({m: round(statistics.mean(v), 3) for m, v in acc.items() if len(v) >= 10})
        print("monthly", len(monthly))
    except Exception as e:
        print("monthly failed:", repr(e)[:160])
    keep = (date.today() - timedelta(days=800)).isoformat()
    daily = {k: daily[k] for k in sorted(daily) if k >= keep}
    if not daily: raise SystemExit("no data")
    last = max(daily)
    # spread to the SNB mortgage statistic
    rates = json.load(open(os.path.join(HERE, "data", "rates.json")))
    fix = rates.get("series", {}).get("fix10", {})
    mon = {}
    for d, y in daily.items(): mon.setdefault(d[:7], []).append(y)
    sp = [(m, round(fix[m] - statistics.mean(v), 3)) for m, v in sorted(mon.items()) if m in fix and len(v) >= 10][-24:]
    vals = [s for _, s in sp]
    ref_m = rates.get("fix10", {}).get("month")
    ref = round(statistics.mean(mon[ref_m]), 3) if ref_m in mon else None
    out = {"source": "Swiss National Bank: data portal cube rendeiduebd (spot rate of Confederation bonds, 10 years) and snb.ch current interest rates",
           "url": "https://data.snb.ch/de/topics/ziredev/cube/rendeiduebd",
           "now": {"date": last, "y": daily[last], "fromPage": last == page},
           "ref": {"month": ref_m, "y": ref},
           "spread": {"months": len(vals), "from": sp[0][0] if sp else None, "to": sp[-1][0] if sp else None,
                      "mean": round(statistics.mean(vals), 2) if vals else None, "lo": round(min(vals), 2) if vals else None, "hi": round(max(vals), 2) if vals else None},
           "monthly": {m: monthly[m] for m in sorted(monthly) if m >= "2008-01"},
           "daily": daily}
    print(json.dumps({k: v for k, v in out.items() if k != "daily"}, ensure_ascii=False))
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
if __name__ == "__main__":
    main()
