"""Offline test of commute_all.query_day() and festive() (no network).
Run: python3 tools/commute_all_day_test.py [path/to/commute_all.py]
Claude Luca 24./25.12.2026: queue order (make_queue); the query day must not fall between 20.12. and 06.01.; files with such a date are due again."""
import os, sys, importlib.util
from datetime import date
spec = importlib.util.spec_from_file_location("ca", sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "commute_all.py")); ca = importlib.util.module_from_spec(spec); spec.loader.exec_module(ca)
cases = [
  ("Fri 25.12.2026 -> Tue 12.01.2027", ca.query_day(date(2026, 12, 25)), date(2027, 1, 12)),
  ("Tue 22.12.2026 -> Tue 12.01.2027", ca.query_day(date(2026, 12, 22)), date(2027, 1, 12)),
  ("Mon 14.12.2026 -> Tue 15.12.2026", ca.query_day(date(2026, 12, 14)), date(2026, 12, 15)),
  ("Wed 16.12.2026 -> Tue 12.01.2027 (22.12. festive)", ca.query_day(date(2026, 12, 16)), date(2027, 1, 12)),
  ("Mon 05.01.2027 -> Tue 12.01.2027 (06.01. festive)", ca.query_day(date(2027, 1, 5)), date(2027, 1, 12)),
  ("Wed 07.01.2027 -> Tue 12.01.2027", ca.query_day(date(2027, 1, 7)), date(2027, 1, 12)),
  ("Tue 09.03.2027 -> Tue 16.03.2027 (next, not same day)", ca.query_day(date(2027, 3, 9)), date(2027, 3, 16)),
  ("festive('2026-12-29')", ca.festive("2026-12-29"), True),
  ("festive('2027-01-06')", ca.festive("2027-01-06"), True),
  ("festive('2027-01-07')", ca.festive("2027-01-07"), False),
  ("festive('2026-12-19')", ca.festive("2026-12-19"), False),
  ("query day never festive (whole year)", all(not ca.festive(ca.query_day(date.fromordinal(date(2026, 1, 1).toordinal() + i))) for i in range(800)), True),
  ("queue: due and incomplete first", ca.make_queue(["a", "b", "c", "d"], ["d", "b"], lambda x: {"a": [1], "b": [1], "c": [], "d": []}[x]), ["b", "a", "d"]),
  ("queue: no due -> incomplete by order", ca.make_queue(["a", "b", "c"], [], lambda x: [1] if x != "b" else []), ["a", "c"]),
  ("queue: each destination once", sorted(ca.make_queue(list("abcdef"), list("fd"), lambda x: [1] if x in "adf" else [])), list("adf")),
  ("query day always a Tuesday", all(ca.query_day(date.fromordinal(date(2026, 1, 1).toordinal() + i)).weekday() == 1 for i in range(800)), True),
]
ok = 0
for label, got, exp in cases:
    r = got == exp; ok += r
    print(("OK  " if r else "FAIL"), label, got)
print(f"{ok}/{len(cases)}")
sys.exit(0 if ok == len(cases) else 1)
