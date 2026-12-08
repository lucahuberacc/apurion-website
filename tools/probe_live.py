# Probe: is the new version live on apurion.com? Checks page text, data files and the live building lookup API.
import json, urllib.request, urllib.parse
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)", "Origin": "https://apurion.com"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8", "replace"), r.headers.get("Access-Control-Allow-Origin")
h, _ = get("https://apurion.com/index.html")
print("LIVE index: building lookup button", "Gebäude suchen" in h, "| m2 block", "Preis pro m² Wohnfläche" in h)
d = json.loads(get("https://apurion.com/data/demo.json")[0])
print("LIVE demo.json: municipalities with m2", sum(1 for m in d["m"].values() if m.get("m2")), "| Rüti", d["m"]["118"].get("m2", {}).get("v", {}).get("2025"))
b, cors = get("https://api3.geo.admin.ch/rest/services/api/SearchServer?" + urllib.parse.urlencode({"searchText": "Dorfstrasse 45 Rüti", "type": "locations", "origins": "address", "sr": "4326", "limit": 2}))
f = json.loads(b)["results"][0]["attrs"]; print("LIVE address search: CORS", cors, "|", f["label"], f["featureId"])
b, cors = get("https://api3.geo.admin.ch/rest/services/api/MapServer/ch.bfs.gebaeude_wohnungs_register/" + f["featureId"] + "?returnGeometry=false&lang=de")
a = json.loads(b)["feature"]["attributes"]; print("LIVE building: CORS", cors, "|", a["strname_deinr"], a["ggdenr"], "flats", a["ganzwhg"], "areas", a["warea"])
