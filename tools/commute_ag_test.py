#!/usr/bin/env python3
"""Offline self-test of commute_ag.py (no network): complete car times, transit budget, continuing, rate limit, yearly refresh,
stored values never lost, Zurich files never written, and Zurich first in commute_all.py."""
import glob, hashlib, json, os, re, sys, tempfile
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_commute
import commute_ag
import commute_all as ca

ca.time.sleep = lambda s: None
n = bad = 0


def ok(c, t):
    global n, bad
    n += 1
    if not c:
        bad += 1
        print("FAIL", t)


def sha():
    return [hashlib.sha1(open(f, "rb").read()).hexdigest() for f in sorted(glob.glob(os.path.join(commute_ag.ZH, "*.json")))]


asked, mode = [], {"a": "ok"}


def jget(url, tries=4):
    asked.append(url)
    if mode["a"] == "429":
        raise ca.RateLimited(url)
    if mode["a"] == "none":
        return None
    if mode["a"] == "empty":
        return {"connections": []}
    return {"connections": [{"duration": "00d00:31:00", "from": {"departure": "2027-01-12T07:10:00"}},
                            {"duration": "00d00:20:00", "from": {"departure": "2027-01-12T08:10:00"}}]}


cars = []


def matrix(orig, dest):
    cars.append((len(orig), len(dest)))
    return {d: {o: 30 if (int(o) + int(d)) % 2 else 70 for o in orig} for d in dest}


ca.jget, ca.car_matrix = jget, matrix
before, out, day = sha(), tempfile.mkdtemp(), date(2027, 1, 8)
zh = json.load(open(os.path.join(commute_ag.ZH, "index.json")))["d"]
coords = {b: (47.2, 8.4) for b in zh}
run = lambda limit, today=day, sec=1e12: commute_ag.run(ca, coords, limit, sec, out, today)
idx = lambda: json.load(open(os.path.join(out, "index.json")))
get = lambda b: json.load(open(os.path.join(out, b + ".json")))

ok(run(0) == 0 and not asked, "no budget: no timetable query")
I = idx()
ag = json.load(open(os.path.join(ca.HERE, "data", "demo_ag.json")))["m"]
ok(set(I["d"]) == (set(zh) | set(ag)) - commute_ag.FIXED, "every Aargau municipality and every Zurich destination, without the fixed places")
ok(all(e["c"] == len(ag) for e in I["d"].values()), "car times complete")
ok(all((e.get("z") == 1) == (b in zh) for b, e in I["d"].items()), "z marks the destinations that Zurich has too")
ok(get("4229")["t"]["4229"] == [0, 0], "own municipality 0")
ok(not check_commute.check(out), "check_commute accepts the files")
ok(run(50) == 50, "budget kept")
ok(all("to=" + I["d"]["4229"]["sid"] in u for u in asked), "Bünzen first")
a = get("4229")
ok(sum(v[0] == 31 for v in a["t"].values()) == 50, "fastest trip leaving 07:00-07:59")
ok(len(cars) == 1, "stored car times are not asked again")
run(200)
ok("f" in idx()["d"]["4229"] and all(v[0] is None for o, v in get("4229")["t"].items() if v[1] == 70), "complete; origins over the limit by car are not asked")
ok(all(get("4229")["t"][o] == v for o, v in a["t"].items() if v[0] is not None), "times of the earlier run unchanged")
for m in ("429", "none"):
    mode["a"], s = m, {b: get(b) for b in idx()["d"]}
    u = run(500)
    ok(u <= 20 and s == {b: get(b) for b in idx()["d"]}, f"{m}: stops, nothing lost")
mode["a"] = "empty"
run(3)
ok(sum(len(get(b)["x"]) for b in idx()["d"]) == 3, "origins without a trip are remembered")
mode["a"], s = "ok", get("4229")
run(5, date(2028, 1, 10))
f = get("4229")
ok(sum(e["p"] for e in idx()["d"].values()) > 0, "other destinations keep their times until their turn")
run(10 ** 6, date(2028, 1, 10))
ok(all(get(b)["pd"] == "2028-01-11" for b, e in idx()["d"].items() if "co" not in e) and idx()["meta"]["transitComplete"] == sum("co" not in e for e in idx()["d"].values()),
   "new timetable year: every destination asked again and complete")
ok(sha() == before, "Zurich files untouched")
# a car time is missing: transit complete, but not "f" before the car time is there
gap, o2 = [True], tempfile.mkdtemp()
ca.car_matrix = lambda orig, dest: {d: {o: v for o, v in t.items() if not (gap[0] and d == "4229" and o == "4001")} for d, t in matrix(orig, dest).items()}
run2 = lambda: commute_ag.run(ca, coords, 300, 1e12, o2, day)
e2 = lambda: json.load(open(os.path.join(o2, "index.json")))["d"]["4229"]
run2()
ok(e2()["c"] == len(ag) - 1 and e2()["p"] > 50 and "f" not in e2(), "car time missing: not complete")
ok(check_commute.check(o2) == [], "still a valid file")
gap[0] = False
run2()
ok(e2()["c"] == len(ag) and e2().get("f") == 1, "car time there: complete")
p = [f for f in os.listdir(out) if f.endswith(".tmp")]
ok(not p, "no half files")
src = open(os.path.join(ca.HERE, "commute_all.py"), encoding="utf-8").read()
ok(re.search(r"if stopped is None and used < MAX_REQ:\n\s+try:\n\s+import commute_ag", src), "commute_all.py: Aargau only after a complete Zurich run")
print(f"{n - bad}/{n}")
sys.exit(bool(bad))
