#!/usr/bin/env python3
"""Probe: how fresh is the 10-year Confederation bond yield on SNB sources (data portal cube vs. snb.ch current rates page)."""
import re, urllib.request
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8-sig", "replace")
print("lastUpdate rendeiduebd:", get("https://data.snb.ch/api/cube/rendeiduebd/lastUpdate")[:200])
t = get("https://data.snb.ch/api/cube/rendeiduebd/data/csv/en?dimSel=D0(CHF),D1(10J)&fromDate=2026-11-15")
print("tail:", t.strip().splitlines()[-6:])
for u in ["https://www.snb.ch/en/srv/current_interest_exchange_rates", "https://www.snb.ch/de/srv/current_interest_exchange_rates"]:
    h = get(u); txt = re.sub(r"<[^>]+>", " ", h); txt = re.sub(r"\s+", " ", txt)
    for m in re.finditer(r"(Confederation bonds|Eidgenössischen? Anleihen|Bundesobligation)[^.]{0,160}", txt):
        print(u[-40:], "|", m.group(0)[:200])
    for m in re.finditer(r"data-[a-z-]*(?:url|src|endpoint)[a-z-]*=\"([^\"]+)\"", h):
        if "json" in m.group(1) or "api" in m.group(1): print("  endpoint", m.group(1)[:200])
