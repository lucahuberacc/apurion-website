#!/usr/bin/env python3
"""Self-test for city_pt.py without network: a query without an answer keeps the previous value (AGENTS.md, rule 4), answers of the
same day are not asked again, and cities without a departure in the hour do not count."""
import json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import city_pt

day = json.load(open(os.path.join(city_pt.HERE, "data", "work_pt.json")))["meta"]["date"]
city_pt.PATH = os.path.join(tempfile.mkdtemp(), "city_pt.json")
old = {"min": 99, "tr": 1, "ph": 3, "day": "2020-01-07"}
json.dump({"t": {"olt": {"4271": old, "4289": {**old, "day": day}}}}, open(city_pt.PATH, "w"))
asked = []
city_pt.ask = lambda origin, dest, days: asked.append((origin, dest, days)) and None
city_pt.main()
t = json.load(open(city_pt.PATH))["t"]
assert t["olt"] == {"4271": old, "4289": {**old, "day": day}}, t["olt"]
city_pt.ask = lambda origin, dest, days: {"min": 5, "tr": 0, "ph": 0 if dest == "8503424" else 4, "day": days[0]}
n = len(asked)
assert n > 200 and all(a[2] == [day] for a in asked)
city_pt.main()
t = json.load(open(city_pt.PATH))["t"]
assert t["olt"]["4271"]["min"] == 5 and t["olt"]["4289"]["min"] == 99 and "261" not in t["rap"]
c = city_pt.candidates(city_pt.PATH)
assert c["olt"]["4271"]["ph"] == 4 and t["sha"] and not c["sha"]
assert city_pt.candidates(city_pt.PATH + "x") == {"olt": {}, "sha": {}, "rap": {}}
print("city_pt_test ok")
