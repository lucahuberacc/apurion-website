# Probe: which open datasets of the Statistical Office of the Canton of Zurich contain rents per municipality?
import json, urllib.request, urllib.parse
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
seen = set()
for q in ["miete", "mietpreis", "nettomiete", "mieten gemeinde", "wohnungsmiete", "einzugsmiete", "bestandesmiete"]:
    u = "https://ckan.opendata.swiss/api/3/action/package_search?" + urllib.parse.urlencode({"q": q, "fq": "organization:statistisches-amt-kanton-zuerich", "rows": 40})
    try: res = json.loads(get(u))["result"]["results"]
    except Exception as e: print("ERR", q, e); continue
    for p in res:
        if p["name"] in seen: continue
        seen.add(p["name"])
        t = p.get("title", {}); t = t.get("de") if isinstance(t, dict) else t
        print("DS", p["name"], "|", t)
        for r in p.get("resources", [])[:4]:
            print("   RES", r.get("format"), r.get("download_url") or r.get("url"))
