"""Offline test of commute_all.station_in() with a mocked transport.opendata.ch (no network).
Run: python3 tools/commute_all_station_test.py [path/to/commute_all.py]
Case 1 (Claude Luca 23.12.2026, Wollerau): a bus stop from the name search must not be returned when the centre search fails."""
import os
import sys, importlib.util
spec = importlib.util.spec_from_file_location("ca", sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "commute_all.py")); ca = importlib.util.module_from_spec(spec); spec.loader.exec_module(ca)
ca.time.sleep = lambda s: None
ca.inside = lambda lon, lat, g: True
BUS = {"id": "8590001", "name": "Wollerau, Oswäldli", "icon": "bus", "coordinate": {"x": 47.19, "y": 8.72}}
TRAIN = {"id": "8503216", "name": "Wollerau", "icon": "train", "coordinate": {"x": 47.19, "y": 8.71}}
def run(name_ans, xy_ans):
    def jget(url, tries=4):
        return xy_ans if "x=" in url else name_ans
    ca.jget = jget
    try:
        return ca.station_in("Wollerau", None, "Wollerau", (47.19, 8.72))
    except ca.SearchFailed as e:
        return ("SearchFailed", e.centre_only)
cases = [
  ("bus by name, centre fails -> centre_only SearchFailed", ({"stations": [BUS]}, None), ("SearchFailed", True)),
  ("nothing by name, centre fails -> centre_only", ({"stations": []}, None), ("SearchFailed", True)),
  ("bus by name, centre finds train -> train", ({"stations": [BUS]}, {"stations": [TRAIN]}), ("8503216", "Wollerau")),
  ("bus by name, centre answers bus only -> bus", ({"stations": [BUS]}, {"stations": [BUS]}), ("8590001", "Wollerau, Oswäldli")),
  ("train by name, centre not asked -> train", ({"stations": [TRAIN]}, None), ("8503216", "Wollerau")),
  ("name fails -> SearchFailed (counted)", (None, None), ("SearchFailed", False)),
  ("nothing at all, both answered -> none", ({"stations": []}, {"stations": []}), (None, None)),
]
ok = 0
for label, (a, b), exp in cases:
    got = run(a, b); r = got == exp; ok += r
    print(("OK  " if r else "FAIL"), label, got)
print(f"{ok}/{len(cases)}")
sys.exit(0 if ok == len(cases) else 1)
