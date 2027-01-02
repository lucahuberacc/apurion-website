#!/usr/bin/env python3
"""Prüft die Daten, die index.html lädt, bevor sie live gehen (nur Standardbibliothek).

Aufruf: python tools/check_data.py [datenordner]   (Standard: data)
Exit 0 = alles gut, 1 = Fehler (jede Fehlerstelle wird ausgegeben).

Vertrauensgrenze:
- Eigene Build-Ausgaben (demo.json, cantons.json, labels.json, rates.json,
  rents_canton.json, bund.json): Werte gehen teils roh ins HTML (z. B. meta.taxYear,
  c.years, c.w/c.h). Darum hier streng: Schlüssel je Gemeinde nur BFS-Nummern,
  Jahre/Masse als Zahlen, kein «<» in Texten oder Schlüsseln, Links nur https.
- Fremdtexte (news.json aus dem Amtsblatt, fin_news.json aus RSS): Titel und
  Strassen stammen von Dritten und enthalten echte Zeichen wie «<» oder «"».
  Sie werden im Browser escaped (esc()); hier nur Aufbau, BFS-Schlüssel und https,
  dazu die von build_news.py berechneten Zähler (Ganzzahlen) und Amtsblatt-IDs (UUID).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from esg_guard import expected_ids, shape as esg_shape   # noqa: E402

BFS = re.compile(r"^\d{1,5}$")
YEAR = re.compile(r"^(19|20)\d\d$")
PER_GDE = ("shapes", "names", "v", "rng", "fx", "efh", "grp", "efh_grp")
URL_KEYS = ("url", "srcUrl", "mapUrl", "href", "u")

errs = []


def err(f, path, msg):
    errs.append(f"{f}: {path}: {msg}")


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def no_lt(f, o, path="$"):
    """Kein «<» in Schlüsseln oder Texten (eigene Dateien)."""
    if isinstance(o, dict):
        for k, v in o.items():
            if "<" in str(k):
                err(f, path, f"Schlüssel mit «<»: {str(k)[:60]!r}")
            no_lt(f, v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            no_lt(f, v, f"{path}[{i}]")
    elif isinstance(o, str) and "<" in o:
        err(f, path, f"Text mit «<»: {o[:60]!r}")


def https(f, o, path="$"):
    """Jeder Wert unter einem Link-Schlüssel muss mit https:// beginnen."""
    if isinstance(o, dict):
        for k, v in o.items():
            p = f"{path}.{k}"
            if k in URL_KEYS and v is not None:
                if not (isinstance(v, str) and v.startswith("https://")):
                    err(f, p, f"Link nicht https: {str(v)[:60]!r}")
            else:
                https(f, v, p)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            https(f, v, f"{path}[{i}]")


def bfs_keys(f, d, path):
    if not isinstance(d, dict):
        err(f, path, "kein Objekt")
        return
    for k in d:
        if not BFS.match(str(k)):
            err(f, path, f"Schlüssel keine BFS-Nummer: {str(k)[:60]!r}")


def year_pair(f, v, path, allow_none=False):
    if v is None and allow_none:
        return
    if not (isinstance(v, list) and len(v) == 2 and all(is_int(y) and 1900 <= y <= 2100 for y in v)):
        err(f, path, f"erwartet [Jahr, Jahr] als Ganzzahlen: {str(v)[:60]!r}")


def num_years_dict(f, d, path):
    """{Jahr: Zahl} (z. B. Indexreihen)."""
    if not isinstance(d, dict):
        err(f, path, "kein Objekt")
        return
    for k, v in d.items():
        if not YEAR.match(str(k)):
            err(f, path, f"Schlüssel kein Jahr: {str(k)[:60]!r}")
        if not is_num(v):
            err(f, f"{path}.{k}", f"keine Zahl: {str(v)[:60]!r}")


def check_demo(f, d):
    m = d.get("meta")
    if not isinstance(m, dict):
        err(f, "$.meta", "fehlt")
        return
    if not is_int(m.get("taxYear")):
        err(f, "$.meta.taxYear", f"keine Ganzzahl: {m.get('taxYear')!r}")
    year_pair(f, m.get("priceYears"), "$.meta.priceYears")
    mp = m.get("map") or {}
    for k in ("w", "h", "km"):
        if not is_num(mp.get(k)):
            err(f, f"$.meta.map.{k}", f"keine Zahl: {mp.get(k)!r}")
    idx = m.get("idx") or {}
    for k in ("buy", "rent"):
        num_years_dict(f, idx.get(k), f"$.meta.idx.{k}")
    for k in ("m", "shapes"):
        bfs_keys(f, d.get(k), f"$.{k}")


PT_KEYS = {"hb", "aar", "bad", "bas", "zug", "luz", "win", "apt"}


def check_demo_ag(f, d):
    """data/demo_ag.json (build_demo_ag.py): Aargau in derselben Form wie demo.json, Preise und Mieten sind Schätzungen."""
    m = d.get("meta") if isinstance(d, dict) else None
    if not isinstance(m, dict):
        err(f, "$.meta", "fehlt")
        return
    if not is_int(m.get("taxYear")):
        err(f, "$.meta.taxYear", f"keine Ganzzahl: {m.get('taxYear')!r}")
    for k in ("w", "h", "km"):
        if not is_num((m.get("map") or {}).get(k)):
            err(f, f"$.meta.map.{k}", "keine Zahl")
    for k in ("etw", "efh"):
        if not is_num((m.get("model") or {}).get(k)):
            err(f, f"$.meta.model.{k}", "Abweichung des Modells fehlt")
    for k in ("m", "shapes"):
        bfs_keys(f, d.get(k), f"$.{k}")
    g = d.get("m") if isinstance(d.get("m"), dict) else {}
    if len(g) < 190 or not all(re.match(r"^4[0-3]\d\d$", str(b)) for b in g):
        err(f, "$.m", "weniger als 190 Gemeinden oder Nummer ausserhalb des Aargaus")
    if set(g) != set(d.get("shapes") or {}):
        err(f, "$.shapes", "Umrisse und Gemeinden passen nicht zusammen")
    for b, x in g.items():
        p = f"$.m.{b}"
        if x.get("pe") != 1:
            err(f, p + ".pe", "Preis nicht als Schätzung markiert")
        for t in ("etw", "efh"):
            v, r = list((x.get(t) or {}).values()), (x.get("rg") or {}).get(t)
            if len(v) != 1 or not is_num(v[0]) or not 200000 < v[0] < 6000000:
                err(f, f"{p}.{t}", f"kein plausibler Preis: {str(v)[:60]!r}")
            elif not (isinstance(r, list) and len(r) == 2 and all(is_num(z) for z in r) and r[0] < v[0] < r[1]):
                err(f, f"{p}.rg.{t}", f"Spanne passt nicht zum Preis: {str(r)[:60]!r}")
        w = x.get("w") or {}                                       # olt: nur Autozeit, für «Nächste Stadt» (kein Ziel der Suche)
        if set(w) - PT_KEYS - {"olt"} or (w.get("olt") or [None])[0] is not None or not all(isinstance(z, list) and len(z) == 2 and all(q is None or is_num(q) for q in z) for z in w.values()):
            err(f, p + ".w", f"unbekanntes Ziel oder keine Minuten: {str(w)[:60]!r}")
        if not (is_num(x.get("tax")) and 30 <= x["tax"] <= 160):
            err(f, p + ".tax", f"kein plausibler Steuerfuss: {str(x.get('tax'))[:20]!r}")


def check_cantons(f, d):
    c = d.get("c")
    if not isinstance(c, dict):
        err(f, "$.c", "fehlt")
        return
    for code, o in c.items():
        p = f"$.c.{code}"
        if not re.match(r"^[a-z]{2}$", code):
            err(f, p, "Kantonskürzel nicht zwei Kleinbuchstaben")
        if not isinstance(o, dict):
            err(f, p, "kein Objekt")
            continue
        year_pair(f, o.get("years"), p + ".years", allow_none=True)
        for k in ("w", "h"):
            if not is_num(o.get(k)):
                err(f, f"{p}.{k}", f"keine Zahl: {o.get(k)!r}")
        for k in PER_GDE:
            if k in o:
                bfs_keys(f, o[k], f"{p}.{k}")
        v = o.get("v") or {}
        for b, x in v.items():
            vals = x.values() if isinstance(x, dict) else [x]
            if isinstance(x, dict):
                for y in x:
                    if not YEAR.match(str(y)):
                        err(f, f"{p}.v.{b}", f"Schlüssel kein Jahr: {str(y)[:60]!r}")
            for z in vals:
                if z is not None and not is_num(z):
                    err(f, f"{p}.v.{b}", f"keine Zahl: {str(z)[:60]!r}")


def check_labels(f, d):
    if not isinstance(d, dict):
        err(f, "$", "kein Objekt")
        return
    for area, arr in d.items():
        if not isinstance(arr, list):
            err(f, f"$.{area}", "keine Liste")
            continue
        for i, e in enumerate(arr):
            p = f"$.{area}[{i}]"
            if not (isinstance(e, dict) and BFS.match(str(e.get("b", ""))) and isinstance(e.get("n"), str)):
                err(f, p, "erwartet {b: BFS-Nummer, n: Text, p: [x, y]}")
                continue
            pt = e.get("p")
            if not (isinstance(pt, list) and len(pt) == 2 and all(is_num(z) for z in pt)):
                err(f, p + ".p", f"erwartet [x, y] als Zahlen: {pt!r}")


def check_rates(f, d):
    for k in ("variable", "fix5", "fix10"):
        o = d.get(k)
        if o is not None and not (isinstance(o, dict) and is_num(o.get("rate"))):
            err(f, f"$.{k}.rate", "keine Zahl")


def check_rents_canton(f, d):
    ys = d.get("years")
    if not isinstance(ys, dict):
        err(f, "$.years", "fehlt")
        return
    for y, o in ys.items():
        if not YEAR.match(str(y)):
            err(f, "$.years", f"Schlüssel kein Jahr: {str(y)[:60]!r}")
        for k, v in (o or {}).items():
            if not is_num(v):
                err(f, f"$.years.{y}.{k}", f"keine Zahl: {str(v)[:60]!r}")
    # Vergleich der Kantone (rechnung.js): 4-Zimmer-Miete je Kanton und Schweiz
    cs = d.get("cantons")
    if not isinstance(cs, dict) or not cs:
        err(f, "$.cantons", "fehlt")
        return
    for y, o in cs.items():
        if not YEAR.match(str(y)) or not isinstance(o, dict):
            err(f, "$.cantons", f"Jahr oder Werte ungültig: {str(y)[:60]!r}")
            continue
        for k in ("zh", "ag", "bl", "ge", "tg", "ch"):
            if not is_num(o.get(k)) or not 500 <= o[k] <= 5000:
                err(f, f"$.cantons.{y}.{k}", f"keine plausible Miete: {str(o.get(k))[:60]!r}")
        if y in ys and is_num(o.get("zh")) and o["zh"] != (ys[y] or {}).get("r4"):
            err(f, f"$.cantons.{y}.zh", "weicht von $.years ab")


DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MONTH = re.compile(r"^\d{4}-\d{2}$")


def check_bund(f, d):
    """Rendite Bundesobligation (build_bund.py) für bundRow() in index.html:
    Datum/Monat gehen in new Date() bzw. mon(), Zahlen in pc()/num2(), spread.months roh ins HTML."""
    now = d.get("now")
    if not isinstance(now, dict):
        err(f, "$.now", "fehlt")
    else:
        if not (isinstance(now.get("date"), str) and DATE.match(now["date"])):
            err(f, "$.now.date", f"kein Datum JJJJ-MM-TT: {str(now.get('date'))[:60]!r}")
        if not (is_num(now.get("y")) and abs(now["y"]) < 20):
            err(f, "$.now.y", f"keine plausible Rendite in %: {str(now.get('y'))[:60]!r}")
    ref = d.get("ref") or {}
    if not isinstance(ref, dict):
        err(f, "$.ref", "kein Objekt")
    else:
        if ref.get("month") is not None and not (isinstance(ref["month"], str) and MONTH.match(ref["month"])):
            err(f, "$.ref.month", f"kein Monat JJJJ-MM: {str(ref['month'])[:60]!r}")
        if ref.get("y") is not None and not is_num(ref["y"]):
            err(f, "$.ref.y", f"keine Zahl: {str(ref['y'])[:60]!r}")
    sp = d.get("spread") or {}
    if not isinstance(sp, dict):
        err(f, "$.spread", "kein Objekt")
    else:
        if "months" in sp and not is_int(sp["months"]):
            err(f, "$.spread.months", f"keine Ganzzahl: {str(sp['months'])[:60]!r}")
        for k in ("mean", "lo", "hi"):
            if sp.get(k) is not None and not is_num(sp[k]):
                err(f, f"$.spread.{k}", f"keine Zahl: {str(sp[k])[:60]!r}")
        for k in ("from", "to"):
            if sp.get(k) is not None and not (isinstance(sp[k], str) and MONTH.match(sp[k])):
                err(f, f"$.spread.{k}", f"kein Monat JJJJ-MM: {str(sp[k])[:60]!r}")
    daily = d.get("daily")
    if not isinstance(daily, dict):
        err(f, "$.daily", "fehlt")
    else:
        for k, v in daily.items():
            if not DATE.match(str(k)) or not is_num(v):
                err(f, f"$.daily.{str(k)[:20]}", f"erwartet Datum: Zahl, ist {str(v)[:40]!r}")
                break


NEWS_COUNTS = ("n90", "n365", "w90", "w365", "r365")
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def news_id(f, it, path):
    """Amtsblatt-ID geht in einen PDF-Link (encodeURIComponent lässt «'» durch): nur UUID oder leer."""
    if isinstance(it, dict) and "id" in it:
        v = it["id"]
        if not (v == "" or (isinstance(v, str) and UUID.match(v))):
            err(f, path + ".id", f"keine UUID: {str(v)[:60]!r}")


def check_news(f, d):
    bfs_keys(f, d.get("m"), "$.m")
    if "names" in d:
        bfs_keys(f, d.get("names"), "$.names")
    # Zähler berechnet build_news.py selbst; index.html setzt sie roh ins HTML (homeNews, newsMuni)
    for b, o in (d.get("m") or {}).items():
        p = f"$.m.{b}"
        if not isinstance(o, dict):
            err(f, p, "kein Objekt")
            continue
        for k in NEWS_COUNTS:
            if k in o and not is_int(o[k]):
                err(f, f"{p}.{k}", f"keine Ganzzahl: {str(o[k])[:60]!r}")
        for i, it in enumerate(o.get("items") or []):
            news_id(f, it, f"{p}.items[{i}]")
    for i, it in enumerate(d.get("canton") or []):
        news_id(f, it, f"$.canton[{i}]")
    if "total30" in d and not is_int(d["total30"]):
        err(f, "$.total30", f"keine Ganzzahl: {str(d['total30'])[:60]!r}")


def check_plz(f, d):
    """data/plz.json (build_plz.py): [PLZ, Ortschaft, BFS-Nr., Kanton(, Gemeinde)]; Namen gehen escaped ins HTML."""
    r = d.get("r") if isinstance(d, dict) else None
    if not isinstance(r, list) or len(r) < 3000:
        err(f, "$.r", "fehlt oder weniger als 3000 Zeilen")
        return
    for i, x in enumerate(r):
        p = f"$.r[{i}]"
        if not isinstance(x, list) or len(x) not in (4, 5):
            err(f, p, "keine Liste mit 4 oder 5 Werten")
            continue
        if not (isinstance(x[0], str) and len(x[0]) == 4 and x[0].isdigit()):
            err(f, p, f"PLZ nicht vierstellig: {str(x[0])[:20]!r}")
        if not (isinstance(x[1], str) and x[1].strip()):
            err(f, p, "Ortschaft leer")
        if not (is_int(x[2]) and 0 < x[2] < 10000):
            err(f, p, f"BFS-Nr. ungültig: {str(x[2])[:20]!r}")
        if not (isinstance(x[3], str) and len(x[3]) == 2 and x[3].isupper()):
            err(f, p, f"Kanton ungültig: {str(x[3])[:20]!r}")
        if len(x) == 5 and not (isinstance(x[4], str) and x[4].strip()):
            err(f, p, "Gemeinde leer")


def check_schools(f, d):
    """data/schools.json: m = gymnasiale Maturitätsquote in Prozent (fehlt: keine Angabe), r = 1 nahe Schaffhausen oder Zug."""
    g = d.get("byBfs") if isinstance(d, dict) else None
    if not isinstance(g, dict) or len(g) < 160:
        err(f, "$.byBfs", "fehlt oder weniger als 160 Gemeinden")
        return
    meta = d.get("meta") or {}
    if not is_int(meta.get("year")) or not is_num(meta.get("canton")) or not 0 < meta["canton"] < 100:
        err(f, "$.meta", "Jahr oder Kantonswert ungültig")
    for b, e in g.items():
        p = f"$.byBfs[{str(b)[:20]!r}]"
        if not BFS.match(str(b)) or not isinstance(e, dict) or set(e) - {"m", "r"} or e.get("r", 1) != 1:
            err(f, p, "BFS-Nummer oder Felder ungültig")
        elif "m" in e and not (is_num(e["m"]) and 0 < e["m"] <= 100):
            err(f, f"{p}.m", f"kein Prozentwert: {str(e['m'])[:20]!r}")


def check_residents(f, d):
    """data/residents.json (build_residents.py): genau die Gemeinden der Seite; nur Anteile, nie die Zahl der Personen einer Gruppe;
    Anteile fehlen, wenn eine Gruppe oder der Rest weniger als 20 Personen zählt."""
    g = d.get("byBfs") if isinstance(d, dict) else None
    m = d.get("meta") if isinstance(d, dict) else None
    if not isinstance(g, dict) or not isinstance(m, dict) or not all(is_int(m.get(k)) and 2000 < m[k] < 2100 for k in ("year", "from", "incYear")):
        err(f, "$", "byBfs oder Jahre in meta fehlen")
        return
    try:
        ids = set(expected_ids(BASE))
    except Exception:  # noqa: BLE001
        ids = set(g)   # demo.json/demo_ag.json fehlen: wird dort gemeldet
    if set(g) != ids:
        err(f, "$.byBfs", f"{len(ids - set(g))} Gemeinden fehlen, {len(set(g) - ids)} unbekannt")
    for b, e in g.items():
        p = f"$.byBfs[{str(b)[:20]!r}]"
        if not BFS.match(str(b)) or not isinstance(e, dict) or set(e) - set("pgakfizx") or not is_int(e.get("p")) or not 50 < e["p"] < 1e6:
            err(f, p, "BFS-Nummer, Felder oder Bevölkerung ungültig")
            continue
        small = lambda v: not is_num(v) or not 0 < v < 100 or min(v, 100 - v) * e["p"] / 100 < 19.5
        a = e.get("a")
        if a is not None and not (isinstance(a, list) and len(a) == 3 and not any(small(v) for v in a) and abs(sum(a) - 100) < .05):
            err(f, f"{p}.a", "keine drei Anteile mit Summe 100 oder Gruppe zu klein")
        if "f" in e and small(e["f"]):
            err(f, f"{p}.f", "kein Anteil oder Gruppe zu klein")
        if any(k in e and not (is_num(e[k]) and -60 < e[k] < 150) for k in "gk"):
            err(f, p, "Veränderung unplausibel")
        if "i" in e and not (is_int(e["i"]) and 20000 < e["i"] < 300000) or "z" in e and not (is_int(e["z"]) and m["incYear"] < e["z"] < 2100):
            err(f, p, "Einkommen oder Fusionsjahr unplausibel")
        if "x" in e and not (isinstance(e["x"], str) and e["x"].strip()):
            err(f, f"{p}.x", "Name der dazugezählten Gemeinde fehlt")


def check_project_links(f, d):
    """data/project_links.json: Amtsblatt-ID -> {u: https-Link, d: Prüfdatum}; von Hand gepflegt."""
    p = d.get("p") if isinstance(d, dict) else None
    if not isinstance(p, dict):
        err(f, "$.p", "fehlt")
        return
    for k, v in p.items():
        if not UUID.match(str(k)):
            err(f, "$.p", f"keine UUID: {str(k)[:60]!r}")
        elif not isinstance(v, dict) or set(v) != {"u", "d"} or not re.fullmatch(r"https://[^\s'\"<>]+", str(v["u"])) or not DATE.match(str(v["d"])):
            err(f, f"$.p.{k}", "erwartet u (https-Link) und d (Datum)")


def check_esg(f, d):
    """data/esg.json (build_esg.py): Aufbau, Prozentwerte 0–100, dw > 0, genau die Gemeinden von demo.json und demo_ag.json.
    intlName stammt aus OpenStreetMap (Fremdtext), darum hier ohne «<»-Prüfung; die Seite zeigt ihn nicht."""
    for e in esg_shape(d):
        err(f, "$", e)
    g = d.get("byBfs") if isinstance(d, dict) else None
    try:
        ids = set(expected_ids(BASE))
    except Exception:  # noqa: BLE001
        return   # demo.json/demo_ag.json fehlen: wird dort gemeldet
    if isinstance(g, dict) and set(g) != ids:
        err(f, "$.byBfs", f"{len(ids - set(g))} Gemeinden fehlen, {len(set(g) - ids)} unbekannt")


def check_steuer(f, d):
    """data/steuer_zh.json, steuer_ag.json (build_tax_hist.py): gleiche Gemeinden wie auf der Seite, letzter Wert = angezeigter Steuerfuss,
    Lücken nur am Anfang (Fusion)."""
    m = d.get("meta") if isinstance(d, dict) else None
    g = d.get("m") if isinstance(d, dict) else None
    if not isinstance(m, dict) or not isinstance(g, dict) or not all(is_int(m.get(k)) and 1990 < m[k] < 2100 for k in ("y0", "y1")):
        err(f, "$", "meta mit y0 und y1 oder m fehlt")
        return
    n, ok = m["y1"] - m["y0"] + 1, lambda v: is_num(v) and 30 <= v <= 160
    for k in ("med", "canton") if "ag" in f else ("med",):
        if not (isinstance(m.get(k), list) and len(m[k]) == n and all(ok(v) for v in m[k])):
            err(f, f"$.meta.{k}", f"nicht {n} plausible Werte")
    for b, l in g.items():
        if not (isinstance(l, list) and len(l) == n):
            err(f, f"$.m.{str(b)[:20]}", f"nicht {n} Jahre")
            continue
        i = next((i for i, v in enumerate(l) if v is not None), n)
        if i == n or not all(ok(v) for v in l[i:]):
            err(f, f"$.m.{str(b)[:20]}", "Lücke nach dem ersten Wert oder kein plausibler Steuerfuss")
    zu = d.get("zu", {})
    bfs_keys(f, zu, "$.zu")
    if "ag" in f and not zu:
        err(f, "$.zu", "Eingemeindungen fehlen")
    for b, l in zu.items() if isinstance(zu, dict) else ():
        if b not in g or not (isinstance(l, list) and l and all(isinstance(x, list) and len(x) == 2 and is_int(x[0]) and m["y0"] < x[0] <= m["y1"]
                                                                and isinstance(x[1], str) and x[1].strip() for x in l)):
            err(f, f"$.zu.{str(b)[:20]}", "erwartet [[Jahr, Gemeinde], ...] einer bekannten Gemeinde")
    try:
        with open(os.path.join(BASE, "demo_ag.json" if "ag" in f else "demo.json"), encoding="utf-8") as fh:
            demo = json.load(fh)
        now, year = {b: x.get("tax") for b, x in demo["m"].items()}, demo["meta"]["taxYear"]
    except Exception:  # noqa: BLE001
        return   # wird bei demo.json gemeldet
    if year != m["y1"] or set(now) != set(g):
        err(f, "$", "letztes Jahr oder Gemeinden passen nicht zur Seite")
    for b in set(now) & set(g):
        if isinstance(g[b], list) and g[b] and g[b][-1] != now[b]:
            err(f, f"$.m.{b}", f"letzter Wert {str(g[b][-1])[:20]} ist nicht der angezeigte {str(now[b])[:20]}")


OWN = {
    "steuer_zh.json": check_steuer,
    "steuer_ag.json": check_steuer,
    "project_links.json": check_project_links,
    "demo.json": check_demo,
    "demo_ag.json": check_demo_ag,
    "cantons.json": check_cantons,
    "labels.json": check_labels,
    "rates.json": check_rates,
    "rents_canton.json": check_rents_canton,
    "bund.json": check_bund,
    "plz.json": check_plz,
    "schools.json": check_schools,
    "residents.json": check_residents,
}
FOREIGN = {"news.json": check_news, "fin_news.json": None, "esg.json": check_esg}


BASE = "data"


def main():
    global BASE
    base = BASE = sys.argv[1] if len(sys.argv) > 1 else "data"
    # Alle JSON-Dateien müssen sich laden lassen
    for name in sorted(os.listdir(base)):
        if not name.endswith(".json"):
            continue
        fp = os.path.join(base, name)
        try:
            with open(fp, encoding="utf-8") as fh:
                d = json.load(fh)
        except Exception as e:  # noqa: BLE001
            err(name, "$", f"kein gültiges JSON ({e})")
            continue
        if name in OWN:
            no_lt(name, d)
            https(name, d)
            OWN[name](name, d)
        elif name in FOREIGN:
            https(name, d)
            if FOREIGN[name]:
                FOREIGN[name](name, d)
    for name in list(OWN) + list(FOREIGN):
        if not os.path.exists(os.path.join(base, name)):
            err(name, "$", "Datei fehlt")
    if errs:
        print(f"check_data: {len(errs)} Fehler")
        for e in errs[:200]:
            print("  " + e)
        return 1
    print(f"check_data: ok ({', '.join(list(OWN) + list(FOREIGN))})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
