# Probe: can the browser look up a building and its dwellings live from geo.admin (GWR layer)?
# Prints the identify result for a point, the feature detail, the CORS header, and the address search.
import json, urllib.request, urllib.parse

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)", "Origin": "https://apurion.com"}
BASE = "https://api3.geo.admin.ch/rest/services/api/"
LAYER = "ch.bfs.gebaeude_wohnungs_register"

def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8", "replace"), r.headers.get("Access-Control-Allow-Origin")

# address search
body, cors = get(BASE + "SearchServer?" + urllib.parse.urlencode({"searchText": "Bahnhofstrasse 10 Rüti", "type": "locations", "sr": "4326", "limit": 3}))
print("SEARCH cors=", cors); print("SEARCH", body[:1500])
try:
    r0 = json.loads(body)["results"][0]["attrs"]; lon, lat = r0.get("lon"), r0.get("lat")
except Exception:
    lon, lat = 8.8547, 47.2605
print("POINT", lon, lat)
q = {"geometry": f"{lon},{lat}", "geometryType": "esriGeometryPoint", "sr": "4326", "layers": "all:" + LAYER,
     "tolerance": "15", "mapExtent": f"{lon-0.002},{lat-0.002},{lon+0.002},{lat+0.002}", "imageDisplay": "400,400,96",
     "returnGeometry": "false", "lang": "de"}
body, cors = get(BASE + "MapServer/identify?" + urllib.parse.urlencode(q))
print("IDENTIFY cors=", cors); print("IDENTIFY", body[:4000])
try:
    res = json.loads(body)["results"]
    fid = res[0].get("featureId") or res[0].get("id")
    body, cors = get(BASE + f"MapServer/{LAYER}/{fid}?" + urllib.parse.urlencode({"lang": "de", "returnGeometry": "false"}))
    print("FEATURE cors=", cors); print("FEATURE", body[:6000])
    body, cors = get(BASE + f"MapServer/{LAYER}/{fid}/htmlPopup?lang=de")
    print("POPUP", body[:3000])
except Exception as e:
    print("ERR", repr(e))
