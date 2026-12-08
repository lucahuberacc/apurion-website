# Probe: where to get Stadt Zürich statistical neighbourhoods (polygons or a neighbourhood code per building).
import json, urllib.parse, urllib.request
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120) as r:
        return r.read(400000).decode("utf-8-sig", "replace"), r.headers.get("Content-Type")
for u in ["https://www.ogd.stadt-zuerich.ch/wfs/geoportal/Statistische_Quartiere?service=WFS&version=1.1.0&request=GetFeature&outputFormat=GeoJSON&typename=adm_statistische_quartiere_map",
          "https://www.ogd.stadt-zuerich.ch/wfs/geoportal/Statistische_Quartiere?service=WFS&version=1.1.0&request=GetCapabilities"]:
    try:
        b, ct = get(u); print("URL", u, ct, b[:600].replace("\n", " "))
    except Exception as e:
        print("ERR", u, e)
for q in ("Statistische Quartiere", "Gebäude- und Wohnungsregister der Stadt Zürich"):
    res = json.loads(get("https://ckan.opendata.swiss/api/3/action/package_search?" + urllib.parse.urlencode({"q": q, "fq": "organization:stadt-zurich", "rows": 5}))[0])["result"]["results"]
    for p in res:
        print("PKG", p["name"])
        for r in p.get("resources", []):
            print("   RES", r.get("format"), r.get("download_url") or r.get("url"))
# columns of the city's GWZ dwellings/buildings CSV, if present
res = json.loads(get("https://ckan.opendata.swiss/api/3/action/package_show?id=gebaude-und-wohnungsregister-der-stadt-zurich-gwz-gemass-gwr-datenmodell")[0])["result"]
for r in res.get("resources", []):
    u = r.get("download_url") or r.get("url") or ""
    if u.lower().endswith(".csv"):
        try:
            b, ct = get(u); print("CSV", u, "| header:", b.split("\n", 1)[0][:1500])
        except Exception as e:
            print("ERR", u, e)
