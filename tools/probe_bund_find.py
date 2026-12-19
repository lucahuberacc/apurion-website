#!/usr/bin/env python3
"""Probe: find the SNB cube that carries current daily spot rates of Confederation bonds (successor of rendoblid)."""
import json, re, urllib.request
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8-sig", "replace")
for u in ["https://data.snb.ch/api/topics/ziredev/en", "https://data.snb.ch/api/topic/ziredev/en", "https://data.snb.ch/json/table/getTopicTables?topicId=ziredev&lang=en",
          "https://data.snb.ch/api/warehouse/cube/ziredev", "https://www.snb.ch/en/srv/current_interest_exchange_rates"]:
    try:
        t = get(u); ids = sorted(set(re.findall(r'"(?:cubeId|id)"\s*:\s*"([a-z0-9]{5,20})"', t)) | set(re.findall(r'cube/([a-z0-9]{5,20})', t)))
        print("OK", u, len(t), ids[:80]); print("  snippet", re.sub(r"\s+", " ", t[:300]))
        for m in re.finditer(r"(Confederation bonds[^<]{0,200})", t): print("  hit", m.group(1)[:200])
    except Exception as e:
        print("FAIL", u, repr(e)[:120])
for c in ["rendeid", "rendeidd", "rendeidm", "rendkas", "rendkasd", "rendkasm", "rendoblidn", "rendoblim2", "rendsptd", "rendsptm", "rendeidgld", "rendeidglm", "rendoblkzd", "rendeidgch", "rendchfd", "rendchfm", "rendeidgdtd"]:
    try:
        d = json.loads(get(f"https://data.snb.ch/api/cube/{c}/dimensions/en")); print("CUBE", c, json.dumps(d)[:400])
    except Exception as e:
        print("no", c, repr(e)[:40])
