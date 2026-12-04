"""Probe: SZU trains (S4 Sihltal, S10 Uetliberg) end at 'Zürich HB SZU', a separate stop from 'Zürich HB'."""
import json, urllib.parse, urllib.request
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u): return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())
for q in ["Zürich HB", "Zürich HB SZU"]:
    d = get("https://transport.opendata.ch/v1/locations?" + urllib.parse.urlencode({"query": q, "type": "station"}))
    print(q, [(s["id"], s["name"]) for s in d["stations"][:4]])
for frm in ["8503096", "8503097", "8503055"]:
    for to in ["Zürich HB", "8503088", "Zürich HB SZU"]:
        d = get("https://transport.opendata.ch/v1/connections?" + urllib.parse.urlencode({"from": frm, "to": to, "date": "2026-12-08", "time": "07:00", "limit": 8}))
        out = []
        for c in d.get("connections", []):
            legs = [(s["journey"]["category"] + str(s["journey"]["number"]), s["arrival"]["station"]["name"]) for s in c["sections"] if s.get("journey")]
            out.append((c["from"]["departure"][11:16], c["duration"][3:8], c["transfers"], c["to"]["station"]["name"], legs))
        print(frm, "->", to); [print("   ", o) for o in out[:6]]
