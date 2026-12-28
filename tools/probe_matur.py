"""Probe: gymnasiale Maturitätsquote und Ausländeranteil je Gemeinde (Kanton Zürich, offene Daten). Nur lesen und ausgeben."""
import json, urllib.parse, urllib.request
def get(u, n=None):
    r = urllib.request.Request(u, headers={"User-Agent": "apurion-probe"})
    with urllib.request.urlopen(r, timeout=60) as f: return f.read(n) if n else f.read()
seen = set()
for q in ("maturitätsquote", "maturitatsquoten", "gymnasiale maturitätsquoten zürich", "ausländeranteil"):
    try:
        d = json.loads(get("https://ckan.opendata.swiss/api/3/action/package_search?rows=8&q=" + urllib.parse.quote(q)))
    except Exception as e: print("SUCHE", q, repr(e)); continue
    for p in d["result"]["results"]:
        if p["id"] in seen: continue
        seen.add(p["id"]); print("PAKET", p.get("name"), "|", p.get("identifier"), "|", json.dumps(p.get("title"), ensure_ascii=False)[:160])
        for r in p.get("resources", []): print("   ", r.get("format"), r.get("license") or r.get("rights"), r.get("download_url") or r.get("url"), r.get("modified"))
        if "maturit" in p.get("name", "") or p.get("identifier", "").startswith("68@"):
            for r in p.get("resources", [])[:3]:
                u = r.get("download_url") or r.get("url")
                try: print("---", u); print(get(u, 1500).decode("utf-8", "replace"))
                except Exception as e: print("FEHLER", u, repr(e))
