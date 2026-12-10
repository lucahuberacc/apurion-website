"""GWR identify around a point (public places only): old vs new parameters of «Meinen Standort verwenden»."""
import json, urllib.parse, urllib.request
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
API = "https://api3.geo.admin.ch/rest/services/api/MapServer/identify?"
PTS = {"Langnau a.A. Bahnhof": (8.5409, 47.2887), "Horgen Bahnhof": (8.5966, 47.2607), "Adliswil Bahnhof": (8.5250, 47.3104)}
def q(x, y, d, tol, geom):
    u = API + urllib.parse.urlencode({"geometry": f"{x},{y}", "geometryType": "esriGeometryPoint", "sr": "4326", "layers": "all:ch.bfs.gebaeude_wohnungs_register",
        "tolerance": tol, "mapExtent": ",".join(map(str, [x-d, y-d, x+d, y+d])), "imageDisplay": "400,400,96", "returnGeometry": geom, "lang": "de"})
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r:
        return json.loads(r.read())
for n, (x, y) in PTS.items():
    a = q(x, y, .0012, 12, "false")["results"]
    b = q(x, y, .004, 80, "true")["results"]
    print(n, "old:", len(a), "with flats:", sum(1 for f in a if (f.get("attributes") or {}).get("ganzwhg")),
          "| new:", len(b), "with flats:", sum(1 for f in b if (f.get("attributes") or {}).get("ganzwhg")))
    if b:
        f = b[0]; print("  keys:", sorted(f.keys()), "attr sample:", {k: f["attributes"].get(k) for k in ("ganzwhg", "gkode", "gkodn", "strname_deinr")}, "geom:", json.dumps(f.get("geometry"))[:160])
