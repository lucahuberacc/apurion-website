#!/usr/bin/env python3
"""Selbsttest für fetch_wiki.py (ohne Netz): richtige Zuordnung bleibt, falsche bricht ab."""
import sys

import fetch_wiki as w

N = {"14": "Wettswil a.A.", "4003": "Buchs (AG)"}
OK = [("14", "Q1", "de", "Wettswil am Albis"), ("14", "Q1", "en", "Wettswil am Albis"), ("4003", "Q2", "de", "Buchs AG")]
CASES = [
    ("richtig", OK, 0),
    ("deutscher Artikel fehlt", OK[1:], 1),
    ("andere Gemeinde", OK[:2] + [("4003", "Q2", "de", "Aarau")], 1),
    ("Nummer doppelt", OK + [("4003", "Q3", "de", "Buchs ZH")], 0),
    ("Nummer doppelt, keiner passt genau", OK[:2] + [("4003", "Q2", "de", "Buchs-Rohr"), ("4003", "Q3", "de", "Buchs ZH")], 1),
]
bad = 0
for name, rows, n in CASES:
    res, errs = w.build(rows, N)
    good = len(errs) == n
    bad += not good
    print("PASS" if good else "FAIL", name, errs)
if w.build(CASES[3][1], N)[0]["4003"] != {"de": "Buchs AG"}:
    bad += 1
    print("FAIL falscher Eintrag gewählt")
if w.build(OK, N)[0]["14"] != {"de": "Wettswil am Albis", "en": "Wettswil am Albis"}:
    bad += 1
    print("FAIL Ergebnis")
sys.exit(1 if bad else 0)
