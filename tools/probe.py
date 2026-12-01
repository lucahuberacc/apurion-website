"""Temporary probe: stop candidates and leg categories for selected municipalities."""
import importlib.util, json, urllib.parse
spec = importlib.util.spec_from_file_location("u", "update-data.py"); u = importlib.util.module_from_spec(spec); spec.loader.exec_module(u)
for q in ["Zumikon", "Egg", "Maur", "Langnau am Albis", "Weiach", "Wangen-Brüttisellen"]:
    d = json.loads(u.get("https://transport.opendata.ch/v1/locations?" + urllib.parse.urlencode({"query": q, "type": "station"})))
    print("==", q, [(s.get("name"), s.get("icon"), s.get("id")) for s in d.get("stations", [])[:8]])
    for st in d.get("stations", [])[:3]:
        c = json.loads(u.get(u.TRANSPORT + "?" + urllib.parse.urlencode({"from": st["id"], "to": "Zürich HB", "date": "2026-12-08", "time": "07:00", "limit": 6})))
        for con in c.get("connections", [])[:6]:
            legs = [((s.get("journey") or {}).get("category"), (s.get("journey") or {}).get("number"), (s.get("departure") or {}).get("station", {}).get("name")) for s in con.get("sections", []) if s.get("journey")]
            print("   ", st["name"], con["from"]["departure"][11:16], con["duration"][3:8], legs)
