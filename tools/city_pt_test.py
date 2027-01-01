#!/usr/bin/env python3
"""Self-test for city_pt.py without network: a query without an answer keeps the previous value (AGENTS.md, rule 4), answers from
one of the canton's days are not asked again, Zurich and Aargau municipalities are asked for the days of their own canton
(work_pt.json and ag_work_pt.json, Apurion 01.01.2027), and cities without a departure in the hour do not count."""
import json, os, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import city_pt

# Copy of the inputs with different days per canton: ZH two days (update-data each month), AG one older day (by hand)
src, tmp = os.path.join(city_pt.HERE, "data"), tempfile.mkdtemp()
os.makedirs(os.path.join(tmp, "data"))
for f in ("zh.json", "ag_work_pt.json", "features_ch.json", "work_pt.json"):
    shutil.copy(os.path.join(src, f), os.path.join(tmp, "data", f))
ZH, AG = ["2027-02-09", "2027-02-23"], ["2027-01-12"]
for f, d in (("work_pt.json", ZH), ("ag_work_pt.json", AG)):
    p = os.path.join(tmp, "data", f); j = json.load(open(p)); j["meta"]["date"], j["meta"]["dates"] = d[0], d; json.dump(j, open(p, "w"))
city_pt.HERE, city_pt.PATH = tmp, os.path.join(tmp, "data", "city_pt.json")
zh = set(json.load(open(os.path.join(src, "zh.json")))["transit"]); ag = set(json.load(open(os.path.join(src, "ag_work_pt.json")))["s"])
stop = {**{b: v["sid"] for b, v in json.load(open(os.path.join(src, "zh.json")))["transit"].items() if v.get("sid")},
        **{b: s[0] for b, s in json.load(open(os.path.join(src, "ag_work_pt.json")))["s"].items()}}

old = {"min": 99, "tr": 1, "ph": 3, "day": "2020-01-07"}
# 4271 (AG) old day -> asked; 4289 (AG) already on the AG day -> kept; 3 (ZH) on the second ZH day -> kept; 2 (ZH) on the AG day -> asked
json.dump({"t": {"olt": {"4271": old, "4289": {**old, "day": AG[0]}}, "rap": {"3": {**old, "day": ZH[1]}, "2": {**old, "day": AG[0]}}}}, open(city_pt.PATH, "w"))
asked = []
city_pt.ask = lambda origin, dest, days: asked.append((origin, dest, list(days))) and None
import contextlib, io
log = io.StringIO()
with contextlib.redirect_stdout(log):
    city_pt.main()
assert "::warning::city_pt Olten AG: 1 values from another day kept" in log.getvalue() and "::warning::city_pt Rapperswil SG ZH: 1 values" in log.getvalue(), log.getvalue()[-600:]
t = json.load(open(city_pt.PATH))["t"]
assert t["olt"] == {"4271": old, "4289": {**old, "day": AG[0]}}, t["olt"]                      # no answer: previous values kept
assert t["rap"]["3"]["day"] == ZH[1] and t["rap"]["2"]["day"] == AG[0]
by = {(o, d): days for o, d, days in asked}
assert len(asked) > 200
assert all(days == (ZH if any(stop.get(b) == o for b in zh) else AG) for o, d, days in asked), "days per canton"
assert (stop["4271"], "8500218") in by and (stop["4289"], "8500218") not in by, "AG: same day kept, old day asked"
assert by[(stop["2"], "8503110")] == ZH and (stop["3"], "8503110") not in by, "ZH: second day kept, other day asked"
m = json.load(open(city_pt.PATH))["meta"]
assert m["dates"] == {"ZH": ZH, "AG": AG}, m
city_pt.ask = lambda origin, dest, days: {"min": 5, "tr": 0, "ph": 0 if dest == "8503424" else 4, "day": days[-1]}
city_pt.main()
t = json.load(open(city_pt.PATH))["t"]
assert t["olt"]["4271"] == {"min": 5, "tr": 0, "ph": 4, "day": AG[0]} and t["olt"]["4289"]["min"] == 99 and "261" not in t["rap"]
assert t["rap"]["2"]["day"] == ZH[1] and t["rap"]["3"]["min"] == 99
c = city_pt.candidates(city_pt.PATH)
assert c["olt"]["4271"]["ph"] == 4 and t["sha"] and not c["sha"]
assert city_pt.candidates(city_pt.PATH + "x") == {"olt": {}, "sha": {}, "rap": {}}
shutil.rmtree(tmp)
print("city_pt_test ok")
