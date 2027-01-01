#!/usr/bin/env python3
"""Selbsttest für tools/esg_guard.py (Schutz von data/esg.json vor Teilausfällen von Overpass und kaputtem Lärmraster).
Nachgestellte Antworten; bei jedem Fehler bleibt die alte Datei Byte für Byte gleich.

Aufruf: python tools/esg_guard_test.py
"""
import copy
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import esg_guard as G  # noqa: E402

with open(os.path.join(ROOT, "data", "esg.json"), encoding="utf-8") as fh:
    OLD = json.load(fh)
IDS = G.expected_ids(os.path.join(ROOT, "data"))
ok = True


def check(name, cond):
    global ok
    ok &= bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def mut(fn):
    d = copy.deepcopy(OLD)
    fn(d["byBfs"])
    return d


def zh(n=None):
    return [b for b, k in IDS.items() if k == "ZH"][:n]


def top(k, kt, n):
    """n Gemeinden des Kantons mit dem höchsten Wert, alle >= 30 %."""
    bs = sorted((b for b, c in IDS.items() if c == kt), key=lambda b: -G._get(OLD["byBfs"][b], k))
    return [b for b in bs if G._get(OLD["byBfs"][b], k) >= 30][:n]


# Overpass-Antworten
def raises(raw):
    try:
        G.osm_elements(raw)
        return False
    except ValueError:
        return True


check("Overpass 200 mit remark und Teilmenge wird abgelehnt", raises(json.dumps({"remark": "runtime error: Query timed out in \"query\" at line 1 after 301 seconds.", "elements": [{"type": "node", "lat": 47.3, "lon": 8.5}]})))
check("Overpass leere Liste wird abgelehnt", raises(json.dumps({"elements": []})))
check("Overpass ohne elements wird abgelehnt", raises(json.dumps({"version": 0.6})))
check("Overpass kaputtes JSON wird abgelehnt", raises("<html>502 Bad Gateway</html>"))
check("Overpass gültige Antwort wird angenommen", G.osm_elements(json.dumps({"elements": [{"type": "node", "id": 1, "lat": 47.3, "lon": 8.5, "tags": {"shop": "supermarket"}}]})) == [{"type": "node", "id": 1, "lat": 47.3, "lon": 8.5, "tags": {"shop": "supermarket"}}])

# Vergleich neue gegen alte Datei
check("heutige Datei gegen sich selbst: ok", G.compare(OLD, OLD, IDS) == [])
check("einzelne echte Nullwerte (3 je Kanton): ok", G.compare(mut(lambda g: [g[b]["infra"].update(doctor=0) for b in top("doctor", "ZH", 3) + top("doctor", "AG", 3)]), OLD, IDS) == [])
check("4 Gemeinden Supermarkt von >= 30 % auf 0 in ZH: Abbruch", any("supermarket" in e for e in G.compare(mut(lambda g: [g[b]["infra"].update(supermarket=0) for b in top("supermarket", "ZH", 4)]), OLD, IDS)))
check("alle Schulen auf 0: Abbruch", G.compare(mut(lambda g: [g[b]["infra"].update(school=0) for b in g]), OLD, IDS) != [])
check("Arzt überall 30 % tiefer: Abbruch (Kantonsmittel)", any("Kantonsmittel" in e for e in G.compare(mut(lambda g: [g[b]["infra"].update(doctor=round(g[b]["infra"]["doctor"] * .7, 1)) for b in g]), OLD, IDS)))
check("Strassenlärm überall 0 (kaputtes Raster): Abbruch", any("road" in e for e in G.compare(mut(lambda g: [g[b].update(road=0) for b in g]), OLD, IDS)))
check("Bahnlärm überall 0: Abbruch", any("rail" in e for e in G.compare(mut(lambda g: [g[b].update(rail=0) for b in g]), OLD, IDS)))
check("Bahnlärm nur in ZH überall 0: Abbruch", any("ZH rail" in e for e in G.compare(mut(lambda g: [g[b].update(rail=0) for b in zh()]), OLD, IDS)))
check("Strassenlärm: 4 ZH-Gemeinden von >= 10 % auf 0: Abbruch", any("ZH road" in e for e in G.compare(mut(lambda g: [g[b].update(road=0) for b in sorted((b for b in zh() if 10 <= OLD["byBfs"][b]["road"] < 30), key=lambda b: OLD["byBfs"][b]["road"])[:4]]), OLD, IDS)))
check("Strassenlärm: 3 ZH-Gemeinden auf 0 bleibt erlaubt", G.compare(mut(lambda g: [g[b].update(road=0) for b in sorted((b for b in zh() if OLD["byBfs"][b]["road"] >= 10), key=lambda b: OLD["byBfs"][b]["road"])[:3]]), OLD, IDS) == [])
def rail_one(g):
    for kt, keep in (("ZH", "14"), ("AG", "4044")):
        for b, k in IDS.items():
            if k == kt:
                g[b]["rail"] = 0.1 if b == keep else 0


def rail_small_half(g):
    for kt in ("ZH", "AG"):
        pos = sorted((b for b, k in IDS.items() if k == kt and OLD["byBfs"][b]["rail"] > 0), key=lambda b: OLD["byBfs"][b]["rail"])
        for b in pos[len(pos) // 2:]:
            g[b]["rail"] = 0


check("Bahnlärm: nur je eine Gemeinde mit 0.1 % übrig: Abbruch", any("rail" in e for e in G.compare(mut(rail_one), OLD, IDS)))
check("Bahnlärm: nur die kleinere Hälfte übrig: Abbruch (Mittel)", any("ZH rail" in e for e in G.compare(mut(rail_small_half), OLD, IDS)) and any("AG rail" in e for e in G.compare(mut(rail_small_half), OLD, IDS)))
check("Register: known = 0 ohne heat und fossil: Abbruch", G.compare(mut(lambda g: [(g[b].update(known=0), g[b].pop("heat", None), g[b].pop("fossil", None)) for b in g]), OLD, IDS) != [])
check("Register: known fehlt: Abbruch", any("known" in e for e in G.compare(mut(lambda g: [g[b].pop("known") for b in g]), OLD, IDS)))
check("Register: Wohnungen durch 10: Abbruch", any("Wohnungen" in e for e in G.compare(mut(lambda g: [g[b].update(dw=max(1, g[b]["dw"] // 10)) for b in g]), OLD, IDS)))
check("Register: Heizart oil fehlt überall: Abbruch", any("Heizart" in e for e in G.compare(mut(lambda g: [g[b].get("heat", {}).pop("oil", None) for b in g]), OLD, IDS)))
check("Angaben infra fehlen überall (leere Liste): Abbruch", G.compare(mut(lambda g: [g[b].pop("infra") for b in g]), OLD, IDS) != [])
check("eine Angabe fehlt bei einer Gemeinde: Abbruch", any("kita" in e for e in G.compare(mut(lambda g: g[zh()[0]]["infra"].pop("kita")), OLD, IDS)))
check("Kanton AG fehlt: Abbruch", any("fehlen" in e for e in G.compare(mut(lambda g: [g.pop(b) for b, k in IDS.items() if k == "AG"]), OLD, IDS)))
check("unbekannte Gemeinde: Abbruch", any("unbekannt" in e for e in G.compare(mut(lambda g: g.update({"99999": g[zh()[0]]})), OLD, IDS)))
check("Wert über 100: Abbruch", G.compare(mut(lambda g: g[zh()[0]]["infra"].update(school=140)), OLD, IDS) != [])

# Schreiben: bei Fehler bleibt die alte Datei gleich, sonst wird ersetzt
tmp = tempfile.mkdtemp()
try:
    for f in ("demo.json", "demo_ag.json", "esg.json"):
        shutil.copy(os.path.join(ROOT, "data", f), tmp)
    path = os.path.join(tmp, "esg.json")
    before = open(path, "rb").read()
    bad = mut(lambda g: [g[b]["infra"].update(supermarket=0) for b in g])
    try:
        G.write_checked(bad, path, tmp)
        stopped = False
    except SystemExit:
        stopped = True
    check("fehlerhafte Datei: Abbruch, alte Datei unverändert", stopped and open(path, "rb").read() == before and not os.path.exists(path + ".tmp"))
    good = copy.deepcopy(OLD)
    good["generated"] = "2027-01-07"
    G.write_checked(good, path, tmp)
    check("gültige Datei wird ersetzt", json.load(open(path, encoding="utf-8"))["generated"] == "2027-01-07")
finally:
    shutil.rmtree(tmp)

print("ALLE OK" if ok else "FEHLER")
sys.exit(0 if ok else 1)
