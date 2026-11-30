"""Temporary probe: inspects candidate data sources from the Actions runner."""
import json, urllib.request, urllib.parse
UA = {"User-Agent": "apurion-data-bot/1.0"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8-sig", errors="replace")
for slug in ["gesamtsteuerfuss-ohne-kirchen", "anteil-gk-a", "anteil-gk-b", "anteil-gk-c", "anteil-gk-d", "anteil-gk-e", "anteil-gk-f", "ov-anteil-modal-split", "reisezeit-zu-zentren-mit-dem-ov"]:
    print("=====", slug)
    try:
        r = json.loads(get("https://ckan.opendata.swiss/api/3/action/package_show?id=" + slug))["result"]
        for res in r["resources"]:
            u = res.get("download_url") or res.get("url")
            print("  res:", res.get("format"), u)
        u = next((res.get("download_url") or res.get("url") for res in r["resources"] if (res.get("format") or "").upper() == "CSV"), None)
        if u:
            lines = get(u).splitlines()
            print("  rows:", len(lines))
            for l in lines[:4] + [x for x in lines if "Adliswil" in x][-2:]:
                print("   |", l[:400])
    except Exception as e:
        print("  ERROR", e)
print("===== transport.opendata.ch")
for q in ["Adliswil", "Langnau am Albis", "Stäfa", "Wald ZH", "Bauma", "Rafz", "Schönenberg ZH", "Winterthur", "Maschwanden"]:
    try:
        u = "https://transport.opendata.ch/v1/connections?" + urllib.parse.urlencode({"from": q, "to": "Zürich HB", "date": "2026-12-01", "time": "07:00", "limit": 6})
        d = json.loads(get(u))
        print(q, "->", d.get("from", {}).get("name"), [(c["from"]["departure"][11:16], c["duration"], c.get("transfers")) for c in d.get("connections", [])])
    except Exception as e:
        print(q, "ERROR", e)
