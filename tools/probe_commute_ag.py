#!/usr/bin/env python3
"""Probe (read only, workflow probe.yaml): runs commute_ag.py into a temporary folder and prints the files as a base64 archive.
Transit: only the first destination (Bünzen), at most MAX_Q queries, and it stops at the first HTTP 429."""
import base64, io, os, sys, tarfile, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import commute_ag
import commute_all as ca
MAX_Q = 196
out = tempfile.mkdtemp()
coords = {b: v["c"] for b, v in ca.outside_municipalities().items()}
commute_ag.run(ca, coords, MAX_Q, 720, out)
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w:xz") as t:
    for f in sorted(os.listdir(out)):
        t.add(os.path.join(out, f), f)
s = base64.b64encode(buf.getvalue()).decode()
print("ARCHIVE", len(s))
for i in range(0, len(s), 4000):
    print("B64", s[i:i + 4000])
