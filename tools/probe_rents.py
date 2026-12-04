# Probe: open rent datasets (any publisher) usable for municipalities in the canton of Zurich.
import json, urllib.request, urllib.parse
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
seen = set()
for q in ["Mietpreis Gemeinde", "Mietpreise Zürich", "Einzugsmiete", "Bestandesmiete", "Nettomiete", "Mietzins", "Angebotsmiete", "loyer commune", "Mieten Region Zürich", "Wohnungsmieten"]:
    u = "https://ckan.opendata.swiss/api/3/action/package_search?" + urllib.parse.urlencode({"q": q, "rows": 30})
    try: res = json.loads(get(u))["result"]["results"]
    except Exception as e: print("ERR", q, e); continue
    for p in res:
        if p["name"] in seen: continue
        seen.add(p["name"])
        t = p.get("title", {}); t = t.get("de") or t.get("en") or t.get("fr") if isinstance(t, dict) else t
        if not any(k in (t or "").lower() for k in ("miet", "loyer", "rent", "wohnungsmarkt")): continue
        org = (p.get("organization") or {}).get("name")
        print("DS", org, "|", p["name"], "|", t, "| terms:", (p.get("resources") or [{}])[0].get("rights") or p.get("license_title"))
        for r in p.get("resources", [])[:3]:
            print("   RES", r.get("format"), r.get("download_url") or r.get("url"))
