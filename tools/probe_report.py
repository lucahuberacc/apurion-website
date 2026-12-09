"""Probe for the «Meine Wohnung» report: Baugesuche CSV columns (header only) and the GWR attribute names of one public building."""
import csv, io, json, urllib.parse, urllib.request
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u, raw=False):
    b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
    return b if raw else json.loads(b)
src = open("build_news.py", encoding="utf-8").read()
import re
url = re.search(r"https://[^\"']+KTZH_00002982_00006183\.csv", src)
print("CSV url found:", bool(url))
if url:
    data = get(url.group(0), raw=True).decode("utf-8-sig", "replace")
    rd = csv.reader(io.StringIO(data)); hdr = next(rd)
    print("CSV columns:", hdr)
# GWR: town hall of Horgen (public building), attributes only
s = get("https://api3.geo.admin.ch/rest/services/api/SearchServer?" + urllib.parse.urlencode({"searchText": "Seestrasse 50 8810 Horgen", "type": "locations", "origins": "address", "limit": 1}))
fid = s["results"][0]["attrs"]["featureId"]
a = get(f"https://api3.geo.admin.ch/rest/services/api/MapServer/ch.bfs.gebaeude_wohnungs_register/{fid}?returnGeometry=false&lang=de")["feature"]["attributes"]
print("GWR keys:", sorted(a.keys()))
print("GWR sample (non-list):", {k: v for k, v in a.items() if not isinstance(v, list) and k in ("gkode", "gkodn", "gastw", "genh1", "gwaerzh1", "gbaup", "gklas", "gkat", "gbauj", "gwaerdath1")})
