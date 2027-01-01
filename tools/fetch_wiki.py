#!/usr/bin/env python3
"""Wikipedia-Artikel je Gemeinde (ZH, AG) -> data/wiki.json: {"generated", "byBfs": {BFS-Nr.: {Sprache: Titel}}}.

Zuordnung über die amtliche BFS-Nummer in Wikidata (P771, CC0), nicht über den Namen: «Buchs», «Stein» oder «Wald» gibt es mehrfach.
Aufgehobene Gemeinden (P576) zählen nicht. Gespeichert werden nur Titel; den Link baut index.html selbst.
Fehlt ein deutscher Artikel, passt ein Titel nicht zum Namen oder ist eine Nummer doppelt vergeben, bricht das Skript ab und die alte Datei bleibt.

Aufruf: python tools/fetch_wiki.py
"""
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from datetime import date

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
LANGS = ("de", "en", "fr", "it", "es")
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", " ", s).split()


def passt(name, titel):
    """Erstes Wort gleich: «Wettswil a.A.» und «Wettswil am Albis», «Buchs (AG)» und «Buchs AG»."""
    a, b = norm(name), norm(titel)
    return bool(a and b and a[0] == b[0])


def build(rows, names):
    """rows: [(BFS-Nr., Wikidata-ID, Sprache, Titel)]. Gibt (Ergebnis, Fehler) zurück."""
    items, out, errs = {}, {}, []
    for b, item, lang, title in rows:
        items.setdefault(b, {}).setdefault(item, {})[lang] = title
    for b, n in names.items():
        E = items.get(b, {})
        # mehrere Einträge (Arni AG neben der früheren Gemeinde Arni-Islisberg): nur der mit genau diesem Namen, sonst Fehler
        pick = list(E.values()) if len(E) < 2 else [t for t in E.values() if norm(t.get("de", "")) == norm(n)]
        t = pick[0] if len(pick) == 1 else {}
        if t:
            out[b] = t
        if len(E) > 1 and not t:
            errs.append(f"{b} {n}: mehrere Einträge {sorted((i, x.get('de')) for i, x in E.items())}")
        elif "de" not in t:
            errs.append(f"{b} {n}: kein deutscher Artikel")
        elif not passt(n, t["de"]):
            errs.append(f"{b} {n}: Titel passt nicht: {t['de']}")
    return {b: {k: out[b][k] for k in LANGS if k in out[b]} for b in names if b in out}, errs


def query(bfs):
    q = """SELECT ?bfs ?item ?lang ?title WHERE { VALUES ?bfs { %s } VALUES ?site { %s }
  ?item wdt:P771 ?bfs. FILTER NOT EXISTS { ?item wdt:P576 ?end }
  ?a schema:about ?item; schema:isPartOf ?site; schema:name ?title; schema:inLanguage ?lang. }""" % (
        " ".join(f'"{b}"' for b in bfs), " ".join(f"<https://{x}.wikipedia.org/>" for x in LANGS))
    req = urllib.request.Request("https://query.wikidata.org/sparql", headers={**UA, "Accept": "application/sparql-results+json"},
                                 data=urllib.parse.urlencode({"query": q}).encode())
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.load(r)
    return [(x["bfs"]["value"], x["item"]["value"].rsplit("/", 1)[-1], x["lang"]["value"], x["title"]["value"]) for x in d["results"]["bindings"]]


def main():
    names = {}
    for f in ("demo.json", "demo_ag.json"):
        with open(os.path.join(DATA, f), encoding="utf-8") as fh:
            names.update({b: m["n"] for b, m in json.load(fh)["m"].items()})
    res, errs = build(query(sorted(names, key=int)), names)
    for e in errs:
        print("FEHLER", e)
    if errs:
        return 1
    with open(os.path.join(DATA, "wiki.json"), "w", encoding="utf-8") as fh:
        json.dump({"generated": date.today().isoformat(), "byBfs": res}, fh, ensure_ascii=False, separators=(",", ":"))
    print("geschrieben", len(res), {x: sum(x in t for t in res.values()) for x in LANGS})
    return 0


if __name__ == "__main__":
    sys.exit(main())
