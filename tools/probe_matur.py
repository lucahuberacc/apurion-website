"""Probe: gymnasiale Maturitätsquote und Ausländeranteil je Gemeinde (Kanton Zürich, offene Daten). Nur lesen und ausgeben."""
import json, urllib.parse, urllib.request
def get(u, n=None):
    r = urllib.request.Request(u, headers={"User-Agent": "apurion-probe"})
    with urllib.request.urlopen(r, timeout=60) as f: return f.read(n) if n else f.read()
API = "https://ckan.opendata.swiss/api/3/action/"
def show(p, sample):
    print("PAKET", p.get("name"), "|", p.get("identifier"), "|", (p.get("title") or {}).get("de") if isinstance(p.get("title"), dict) else p.get("title"))
    for r in p.get("resources", []): print("RES", r.get("format"), r.get("license") or r.get("rights"), r.get("download_url") or r.get("url"), r.get("modified"))
    if sample:
        print("TEXT", json.dumps(p.get("description"), ensure_ascii=False)[:900])
        for r in p.get("resources", []):
            u = r.get("download_url") or r.get("url")
            try:
                L = get(u).decode("utf-8", "replace").splitlines(); print("DATEI", u, len(L), "Zeilen")
                for x in L[:4] + L[-3:]: print("ZEILE", x[:300])
            except Exception as e: print("FEHLER", u, repr(e))
for q in ("organization:bildungsstatistik-kanton-zuerich", "name:auslanderanteil"):
    try:
        for p in json.loads(get(API + "package_search?rows=100&fq=" + urllib.parse.quote(q)))["result"]["results"]:
            show(p, "matur" in p.get("name", "") or p.get("name") == "auslanderanteil")
    except Exception as e: print("FEHLER", q, repr(e))
