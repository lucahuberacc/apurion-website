#!/usr/bin/env python3
"""Runs city_pt.py in the read-only probe workflow and prints data/city_pt.json to the log (nothing is committed).
Also prints id, name and coordinates of the three stations, to check DEST in city_pt.py."""
import os, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import city_pt
from work_pt import jget

for sid, name, la, lo in city_pt.DEST.values():
    r = jget("https://transport.opendata.ch/v1/locations?" + urllib.parse.urlencode({"query": name, "type": "station"})) or {}
    print("STATION", sid, la, lo, [(s.get("id"), s.get("name"), s.get("coordinate")) for s in (r.get("stations") or [])[:2]], flush=True)
city_pt.main()
print("JSON " + open(city_pt.PATH).read())
