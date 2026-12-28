"""Probe: Eintrag 672 im Datenkatalog des Kantons Zürich mit allen Datei-Adressen, danach jede Adresse einmal abrufen. Nur lesen und ausgeben."""
import json, urllib.request
def get(u, s=60):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (apurion.com open data)"}), timeout=s) as f: return f.read().decode("utf-8", "replace")
d = json.loads(get("https://www.web.statistik.zh.ch/ogd/daten/zhweb.json"))
L = d.get("dataset") or d.get("datasets") or []
print("KATALOG", len(L))
for x in L:
    t = json.dumps(x, ensure_ascii=False)
    if "aturit" in str(x.get("title")) or str(x.get("identifier")).startswith("672@"):
        print("SATZ", x.get("identifier"), "|", x.get("title"), "|", x.get("modified"))
        for r in x.get("distribution") or []:
            u = r.get("downloadUrl") or r.get("downloadURL") or r.get("accessUrl") or r.get("accessURL")
            u = u[0] if isinstance(u, list) else u
            print("DATEI", r.get("title"), u, r.get("license") or r.get("rights"))
            try:
                c = get(u, 40).splitlines(); print("OK", len(c)); [print("ZEILE", z[:250]) for z in c[:4] + c[-2:]]
            except Exception as e: print("FEHLER", repr(e))
