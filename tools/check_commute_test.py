#!/usr/bin/env python3
"""Offline self-test of tools/check_commute.py (no network)."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_commute  # noqa: E402

GOOD_IDX = {"meta": {"updated": "2026-12-22"},
            "d": {"141": {"n": "Thalwil", "k": "zh", "p": 1, "c": 2}, "261": {"n": "Zürich", "k": "zh", "p": 0, "c": 1}}}
GOOD = {"141": {"pd": "2027-01-12", "t": {"1": [20, 13], "2": [None, 16]}, "x": ["3"]},
        "261": {"pd": None, "t": {"1": [None, 9]}}}


def run(idx, files, raw=None):
    with tempfile.TemporaryDirectory() as d:
        if idx is not None:
            json.dump(idx, open(os.path.join(d, "index.json"), "w"))
        for b, f in files.items():
            json.dump(f, open(os.path.join(d, b + ".json"), "w"))
        for name, text in (raw or {}).items():
            open(os.path.join(d, name), "w").write(text)
        return check_commute.check(d)


def cp(x):
    return json.loads(json.dumps(x))


fails = 0


def expect(name, errs, ok):
    global fails
    good = (not errs) == ok
    fails += not good
    print(("PASS " if good else "FAIL ") + name + ("" if good else f" -> {errs}"))


expect("good data", run(GOOD_IDX, GOOD), True)
expect("cut-off file", run(GOOD_IDX, {"261": GOOD["261"]}, {"141.json": '{"pd":null,"t":{"1":[20,'}), False)
expect("index missing", run(None, GOOD), False)
expect("cut-off index", run(None, GOOD, {"index.json": '{"meta":{'}), False)
f = cp(GOOD); del f["261"]
expect("file missing for index entry", run(GOOD_IDX, f), False)
f = cp(GOOD); f["999"] = {"pd": None, "t": {}}
expect("file without index entry", run(GOOD_IDX, f), False)
i = cp(GOOD_IDX); i["d"]["141"]["p"] = 2
expect("p does not match", run(i, GOOD), False)
i = cp(GOOD_IDX); i["d"]["141"]["c"] = 1
expect("c does not match", run(i, GOOD), False)
f = cp(GOOD); f["141"]["t"]["1"] = [-5, 13]
expect("negative minutes", run(GOOD_IDX, f), False)
f = cp(GOOD); f["141"]["t"]["1"] = [20.5, 13]
expect("fractional minutes", run(GOOD_IDX, f), False)
f = cp(GOOD); f["141"]["t"]["1"] = [True, 13]
expect("bool as minutes", run(GOOD_IDX, f), False)
f = cp(GOOD); f["141"]["t"]["1"] = [20]
expect("pair too short", run(GOOD_IDX, f), False)
f = cp(GOOD); f["141"]["pd"] = "29.12.2026"
expect("bad date", run(GOOD_IDX, f), False)
f = cp(GOOD); f["141"]["x"] = [3]
expect("x not strings", run(GOOD_IDX, f), False)
f = cp(GOOD); del f["141"]["t"]
expect("t missing", run(GOOD_IDX, f), False)
i = cp(GOOD_IDX); i["d"]["141"] = None
expect("index entry null", run(i, GOOD), False)
i = cp(GOOD_IDX); del i["d"]["141"]["n"]
expect("index entry without name", run(i, GOOD), False)
i = cp(GOOD_IDX); i["d"]["141"]["n"] = " "
expect("index entry with empty name", run(i, GOOD), False)
i = cp(GOOD_IDX); del i["d"]["141"]["k"]
expect("index entry without canton", run(i, GOOD), False)
i = cp(GOOD_IDX); i["d"]["141"]["k"] = None
expect("index entry with canton null", run(i, GOOD), False)
i = cp(GOOD_IDX); i["d"]["141"]["k"] = ""
expect("index entry with empty canton", run(i, GOOD), False)


def run_ag(idx, files):
    with tempfile.TemporaryDirectory() as d:
        os.mkdir(os.path.join(d, "ag"))
        json.dump(idx, open(os.path.join(d, "ag", "index.json"), "w"))
        for b, f in files.items():
            json.dump(f, open(os.path.join(d, "ag", b + ".json"), "w"))
        return check_commute.check_ag(d)


AG_IDX = {"meta": {"origins": 2}, "d": {"4229": {"n": "Bünzen", "k": "ag", "p": 1, "c": 2}}}
AG = {"4229": {"pd": "2027-01-12", "t": {"4001": [40, 30], "4229": [None, 0]}, "x": []}}
expect("ag: good data", run_ag(AG_IDX, AG), True)
f = cp(AG); f["4229"]["t"]["4001"] = [40, None]; i = cp(AG_IDX); i["d"]["4229"]["c"] = 1
expect("ag: car time missing", run_ag(i, f), False)
expect("ag: file missing", run_ag(AG_IDX, {}), False)
with tempfile.TemporaryDirectory() as d:
    expect("ag: no folder", check_commute.check_ag(d), True)

print("check_commute_test: " + ("ok" if not fails else f"{fails} failed"))
sys.exit(1 if fails else 0)
