#!/usr/bin/env python3
"""Schutz für data/esg.json (build_esg.py, Lauf vierteljährlich): eine neue Datei ersetzt die alte nur,
wenn sie vollständig ist und nicht nach einem Teilausfall von Overpass oder einem kaputten Lärmraster aussieht.

Nur Standardbibliothek, damit pr-checks den Selbsttest ohne numpy/rasterio ausführen kann.
Die Schwellen (mehr als 3 Gemeinden von mindestens 30 % auf 0, bei Lärm 10 %; vorher über 0 und jetzt überall 0; kleine Anteile: Zahl über 0 und Mittel mindestens die Hälfte; Register: Wohnungen und bekannte Heizungen höchstens 20 % weniger, keine Heizart verschwindet; Kantonsmittel mehr als 20 % tiefer) sind
Prüfgrenzen gegen Ausfälle, keine fachlichen Werte (Claude Luca, Apurion, Katelyn im Drive, 01.01.2027).
"""
import json
import math
import os

INFRA = ("supermarket", "school", "kita", "pharmacy", "doctor")
NOISE = ("road", "rail")
KM = ("hospitalKm", "intlKm")
MAX_DROP_TO_ZERO = 3      # Gemeinden je Kanton und Angebot, die von >= 30 % auf genau 0 fallen dürfen
DROP_FROM = 30.0
DROP_FROM_K = {"road": 10.0, "rail": 10.0}   # Lärmanteile sind kleiner (Strasse Ø 22–24 %, Bahn höchstens 12.5 %)
MEAN_MIN = 5.0            # Kantonsmittel darunter (z. B. Bahnlärm < 1 %) wird nicht verglichen
MEAN_KEEP = 0.8           # neues Kantonsmittel mindestens 80 % des alten
LOW_MIN_TOWNS = 10        # kleine Anteile (Mittel < MEAN_MIN, z. B. Bahnlärm): ab so vielen Gemeinden über 0 ...
LOW_KEEP = 0.5            # ... müssen Zahl der Gemeinden über 0 und Mittel mindestens halb so gross bleiben
GWR = ("known", "fossil", "heat")


def osm_elements(raw):
    """Elemente einer Overpass-Antwort, oder Fehler. Overpass bricht bei Zeit- oder Speichergrenze mit Status 200 ab und
    meldet das nur in «remark» (https://wiki.openstreetmap.org/wiki/Overpass_API/Wording); dann ist die Liste leer oder unvollständig."""
    d = json.loads(raw)
    if d.get("remark"):
        raise ValueError("remark: " + str(d["remark"])[:160])
    els = d.get("elements")
    if not isinstance(els, list) or not els:
        raise ValueError("no elements")
    return els


def pct(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and 0 <= x <= 100


def expected_ids(data_dir="data"):
    """Kanton je BFS-Nummer aus den Gemeindelisten, die die Seite zeigt."""
    out = {}
    for name, kt in (("demo.json", "ZH"), ("demo_ag.json", "AG")):
        with open(os.path.join(data_dir, name), encoding="utf-8") as fh:
            for b in json.load(fh)["m"]:
                out[str(b)] = kt
    return out


def shape(d):
    """Aufbau einer esg.json (auch von tools/check_data.py benutzt). Liste der Fehler."""
    errs = []
    g = d.get("byBfs") if isinstance(d, dict) else None
    if not isinstance(g, dict) or not g:
        return ["byBfs fehlt oder leer"]
    if not isinstance(d.get("generated"), str):
        errs.append("generated fehlt")
    for b, e in g.items():
        p = f"byBfs[{str(b)[:12]!r}]"
        if not str(b).isdigit() or len(str(b)) > 5 or not isinstance(e, dict):
            errs.append(f"{p}: keine BFS-Nummer oder kein Objekt")
            continue
        if not isinstance(e.get("dw"), int) or isinstance(e.get("dw"), bool) or e["dw"] <= 0:
            errs.append(f"{p}.dw: keine Zahl > 0")
        for k in ("known", "fossil") + NOISE:
            if k in e and not pct(e[k]):
                errs.append(f"{p}.{k}: kein Wert 0–100")
        for k, v in (e.get("heat") or {}).items():
            if not pct(v):
                errs.append(f"{p}.heat.{k}: kein Wert 0–100")
        f = e.get("infra")
        if f is not None:
            if not isinstance(f, dict):
                errs.append(f"{p}.infra: kein Objekt")
                continue
            for k in INFRA:
                if k in f and not pct(f[k]):
                    errs.append(f"{p}.infra.{k}: kein Wert 0–100")
            for k in KM:
                if k in f and not (isinstance(f[k], (int, float)) and math.isfinite(f[k]) and 0 <= f[k] < 500):
                    errs.append(f"{p}.infra.{k}: keine Distanz")
            if "intlName" in f and not isinstance(f["intlName"], str):
                errs.append(f"{p}.infra.intlName: kein Text")
    return errs


def _get(e, k):
    return (e.get("infra") or {}).get(k) if k in INFRA or k in KM else e.get(k)


def compare(new, old, ids):
    """Neue Datei gegen erwartete Gemeinden und die alte Datei prüfen. Liste der Fehler (leer = ersetzen erlaubt)."""
    errs = shape(new)
    if errs:
        return errs
    g = new["byBfs"]
    miss, extra = sorted(set(ids) - set(g)), sorted(set(g) - set(ids))
    if miss:
        errs.append(f"{len(miss)} Gemeinden fehlen, z. B. {miss[:5]}")
    if extra:
        errs.append(f"{len(extra)} unbekannte Gemeinden, z. B. {extra[:5]}")
    for b in set(ids) & set(g):
        for k in INFRA + NOISE:
            if _get(g[b], k) is None:
                errs.append(f"{b}: {k} fehlt")
    o = (old or {}).get("byBfs") or {}
    for b in set(o) & set(g):
        for k in INFRA + NOISE + KM + GWR:
            if _get(o[b], k) is not None and _get(g[b], k) is None:
                errs.append(f"{b}: {k} war vorhanden und fehlt jetzt")
    for kt in sorted(set(ids.values())):
        bs = [b for b, c in ids.items() if c == kt and b in g and b in o]
        for k in INFRA + NOISE:
            pairs = [(_get(o[b], k), _get(g[b], k)) for b in bs]
            pairs = [(a, n) for a, n in pairs if pct(a) and pct(n)]
            if not pairs:
                continue
            lim = DROP_FROM_K.get(k, DROP_FROM)
            zero = sum(1 for a, n in pairs if a >= lim and n == 0)
            ma, mn = sum(a for a, _ in pairs) / len(pairs), sum(n for _, n in pairs) / len(pairs)
            print(f"esg guard {kt} {k}: mean {ma:.1f} -> {mn:.1f}, zeros {sum(1 for a, _ in pairs if a == 0)} -> {sum(1 for _, n in pairs if n == 0)}, "
                  f">= {lim:.0f} % -> 0: {zero}, changed > 10 points: {sum(1 for a, n in pairs if abs(a - n) > 10)}")
            if zero > MAX_DROP_TO_ZERO:
                errs.append(f"{kt} {k}: {zero} Gemeinden fallen von >= {lim:.0f} % auf 0")
            if any(a > 0 for a, _ in pairs) and all(n == 0 for _, n in pairs):
                errs.append(f"{kt} {k}: vorher Werte über 0, jetzt überall 0")
            if ma >= MEAN_MIN and mn < MEAN_KEEP * ma:
                errs.append(f"{kt} {k}: Kantonsmittel {ma:.1f} -> {mn:.1f} (mehr als {100 - 100 * MEAN_KEEP:.0f} % tiefer)")
            pa, pn = sum(1 for a, _ in pairs if a > 0), sum(1 for _, n in pairs if n > 0)
            if ma < MEAN_MIN and pa >= LOW_MIN_TOWNS and (pn < LOW_KEEP * pa or mn < LOW_KEEP * ma):
                errs.append(f"{kt} {k}: Gemeinden über 0 {pa} -> {pn}, Mittel {ma:.2f} -> {mn:.2f} (weniger als die Hälfte)")
        # Gebäude- und Wohnungsregister: Wohnungen, Anteil bekannter Heizungen, Heizarten
        dwa, dwn = sum(o[b]["dw"] for b in bs), sum(g[b]["dw"] for b in bs)
        kn = [(o[b].get("known"), g[b].get("known")) for b in bs]
        ka = sum(a for a, _ in kn if pct(a)) / max(1, len(bs)); kb = sum(n for _, n in kn if pct(n)) / max(1, len(bs))
        ha = {t for b in bs for t, v in (o[b].get("heat") or {}).items() if v > 0}
        hn = {t for b in bs for t, v in (g[b].get("heat") or {}).items() if v > 0}
        hk = [(_get(o[b], "hospitalKm"), _get(g[b], "hospitalKm")) for b in bs]
        hk = [(a, n) for a, n in hk if a is not None and n is not None]
        print(f"esg guard {kt} GWR: dwellings {dwa} -> {dwn}, known mean {ka:.1f} -> {kb:.1f}, heating types {sorted(ha)} -> {sorted(hn)}"
              + (f", hospitalKm mean {sum(a for a, _ in hk) / len(hk):.2f} -> {sum(n for _, n in hk) / len(hk):.2f}" if hk else ""))
        if bs and dwn < MEAN_KEEP * dwa:
            errs.append(f"{kt}: Wohnungen {dwa} -> {dwn} (mehr als {100 - 100 * MEAN_KEEP:.0f} % weniger)")
        if ka >= MEAN_MIN and kb < MEAN_KEEP * ka:
            errs.append(f"{kt} known: Kantonsmittel {ka:.1f} -> {kb:.1f} (mehr als {100 - 100 * MEAN_KEEP:.0f} % tiefer)")
        if ha - hn:
            errs.append(f"{kt}: Heizart fehlt im ganzen Kanton: {sorted(ha - hn)}")
    return errs


def write_checked(res, path="data/esg.json", data_dir="data"):
    """Nur ersetzen, wenn compare() nichts findet; sonst SystemExit, die alte Datei bleibt unverändert."""
    old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            old = json.load(fh)
    errs = compare(res, old, expected_ids(data_dir))
    if errs:
        for e in errs[:50]:
            print("ESG GUARD", e)
        raise SystemExit(f"esg.json not replaced: {len(errs)} problems")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, separators=(",", ":"))
    os.replace(tmp, path)
