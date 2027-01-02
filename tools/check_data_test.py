#!/usr/bin/env python3
"""Selbsttest für tools/check_data.py: echte Daten bestehen, eingeschleuste Werte fallen durch.

Aufruf: python tools/check_data_test.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHECK = os.path.join(HERE, "check_data.py")
FILES = ["steuer_zh.json", "steuer_ag.json", "demo.json", "demo_ag.json", "cantons.json", "labels.json", "rates.json", "rents_canton.json", "bund.json", "plz.json", "schools.json", "residents.json", "project_links.json", "news.json", "fin_news.json", "esg.json"]


def run(base):
    r = subprocess.run([sys.executable, CHECK, base], capture_output=True, text=True)
    return r.returncode, r.stdout


def first_bfs(d):
    return next(iter(d))


def case(name, fn):
    tmp = tempfile.mkdtemp()
    try:
        for f in FILES:
            shutil.copy(os.path.join(ROOT, "data", f), tmp)
        fn(tmp)
        code, out = run(tmp)
        return name, code, out
    finally:
        shutil.rmtree(tmp)


def edit(base, f, mut):
    p = os.path.join(base, f)
    with open(p, encoding="utf-8") as fh:
        d = json.load(fh)
    mut(d)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False)


def m_tax(d):
    d["meta"]["taxYear"] = "<img id=ty src=x>"


def m_ag_est(d):
    del d["m"]["4001"]["pe"]


def m_st_last(d):
    d["m"]["4239"][-1] += 1


def m_st_gap(d):
    d["m"]["131"][5] = None


def m_st_tag(d):
    d["meta"]["med"][0] = "107<b>"


def m_st_zu(d):
    d["zu"]["4095"][0][0] = "2020"


def m_st_weg(d):
    del d["m"]["4001"]


def m_ag_tax(d):
    d["m"]["4001"]["tax"] = "96<b>"


def m_ag_key(d):
    d["m"]["230"] = d["m"]["4001"]


def m_years(d):
    d["c"]["bl"]["years"] = ["2008' onfocus='x", 2025]


def m_wh(d):
    d["c"]["tg"]["w"] = "1000\" onload=\"x"


def m_key(d):
    v = d["c"]["ge"]["names"]
    v["<b>x</b>"] = "y"


def m_url(d):
    d["c"]["bl"]["url"] = "javascript:alert(1)"


def m_links(d):
    next(iter(d["p"].values()))["u"] = "javascript:alert(1)"


def m_schools(d):
    d["byBfs"]["151"]["m"] = 510


def m_label(d):
    d["zh"][0]["n"] = "<i>Zürich</i>"



def m_bund_months(d):
    d["spread"]["months"] = "24<img src=x>"


def m_bund_date(d):
    d["now"]["date"] = "2026-12-18\" onerror=\"x"


def m_bund_y(d):
    d["now"]["y"] = "0.5"


def m_news(d):
    d["m"]["<svg onload=x>"] = d["m"][first_bfs(d["m"])]


def m_news_url(d):
    d["srcUrl"] = "http://example.org"


def m_news_count(d):
    d["m"][first_bfs(d["m"])]["n90"] = "<img src=x onerror=alert(1)>"


def m_news_id(d):
    for o in d["m"].values():
        if o.get("items"):
            o["items"][0]["id"] = "x' onmouseover='alert(1)"
            return


def m_rate(d):
    d["fix10"]["rate"] = "2.0<b>"


def m_price_years(d):
    d["meta"]["priceYears"] = [2007]


def m_plz_bfs(d):
    d["r"][0][2] = "261"


def m_plz_name(d):
    d["r"][0][1] = "<img src=x>"


def main():
    ok = True
    code, out = run(os.path.join(ROOT, "data"))
    print(("PASS" if code == 0 else "FAIL") + " echte Daten bestehen: " + out.strip())
    ok &= code == 0
    bad = [
        ("demo meta.taxYear mit Tag", lambda b: edit(b, "demo.json", m_tax)),
        ("demo meta.priceYears unvollständig", lambda b: edit(b, "demo.json", m_price_years)),
        ("demo_ag Preis nicht als Schätzung markiert", lambda b: edit(b, "demo_ag.json", m_ag_est)),
        ("demo_ag Steuerfuss mit Tag", lambda b: edit(b, "demo_ag.json", m_ag_tax)),
        ("Steuerverlauf letzter Wert falsch", lambda b: edit(b, "steuer_ag.json", m_st_last)),
        ("Steuerverlauf Lücke", lambda b: edit(b, "steuer_zh.json", m_st_gap)),
        ("Steuerverlauf Median mit Tag", lambda b: edit(b, "steuer_zh.json", m_st_tag)),
        ("Steuerverlauf Eingemeindung Jahr als Text", lambda b: edit(b, "steuer_ag.json", m_st_zu)),
        ("Steuerverlauf Gemeinde fehlt", lambda b: edit(b, "steuer_ag.json", m_st_weg)),
        ("demo_ag fremde Gemeinde", lambda b: edit(b, "demo_ag.json", m_ag_key)),
        ("cantons c.bl.years als Text", lambda b: edit(b, "cantons.json", m_years)),
        ("cantons c.tg.w als Text", lambda b: edit(b, "cantons.json", m_wh)),
        ("cantons Gemeinde-Schlüssel mit Tag", lambda b: edit(b, "cantons.json", m_key)),
        ("cantons url javascript:", lambda b: edit(b, "cantons.json", m_url)),
        ("project_links Link ohne https", lambda b: edit(b, "project_links.json", m_links)),
        ("schools Anteil über 100 %", lambda b: edit(b, "schools.json", m_schools)),
        ("residents Gemeinde fehlt", lambda b: edit(b, "residents.json", lambda d: d["byBfs"].pop("14"))),
        ("residents Kopfzahl statt Anteil", lambda b: edit(b, "residents.json", lambda d: d["byBfs"]["14"].update(f=943))),
        ("residents Gruppe unter 20 Personen", lambda b: edit(b, "residents.json", lambda d: d["byBfs"]["4288"].update(f=6.3))),
        ("residents fremdes Feld", lambda b: edit(b, "residents.json", lambda d: d["byBfs"]["14"].update(nat="IT"))),
        ("labels Name mit Tag", lambda b: edit(b, "labels.json", m_label)),
        ("rates fix10.rate als Text", lambda b: edit(b, "rates.json", m_rate)),
        ("news Gemeinde-Schlüssel mit Tag", lambda b: edit(b, "news.json", m_news)),
        ("news srcUrl http", lambda b: edit(b, "news.json", m_news_url)),
        ("news Zähler n90 mit Tag", lambda b: edit(b, "news.json", m_news_count)),
        ("news Amtsblatt-ID mit «'»", lambda b: edit(b, "news.json", m_news_id)),
        ("bund spread.months mit Tag", lambda b: edit(b, "bund.json", m_bund_months)),
        ("bund now.date mit Attribut", lambda b: edit(b, "bund.json", m_bund_date)),
        ("bund now.y als Text", lambda b: edit(b, "bund.json", m_bund_y)),
        ("plz BFS-Nr. als Text", lambda b: edit(b, "plz.json", m_plz_bfs)),
        ("plz Ortschaft mit Tag", lambda b: edit(b, "plz.json", m_plz_name)),
        ("demo.json fehlt", lambda b: os.remove(os.path.join(b, "demo.json"))),
        ("esg.json fehlt", lambda b: os.remove(os.path.join(b, "esg.json"))),
        ("esg Supermarkt 120 %", lambda b: edit(b, "esg.json", lambda d: d["byBfs"]["261"]["infra"].update(supermarket=120))),
        ("esg dw 0", lambda b: edit(b, "esg.json", lambda d: d["byBfs"]["261"].update(dw=0))),
        ("esg Gemeinde fehlt", lambda b: edit(b, "esg.json", lambda d: d["byBfs"].pop("4001"))),
        ("esg byBfs leer", lambda b: edit(b, "esg.json", lambda d: d.update(byBfs={}))),
    ]
    for name, fn in bad:
        n, code, out = case(name, fn)
        good = code == 1
        ok &= good
        print(("PASS" if good else "FAIL") + f" fällt durch: {n}" + ("" if good else f" (exit {code})"))
    # Fremdtext mit «<» und «"» in news.json bleibt erlaubt (wird im Browser escaped)
    def m_news_text(d):
        b = first_bfs(d["m"])
        items = d["m"][b].get("items") or []
        if items:
            items[0]["t"] = 'Wärmepumpe bis < 2 m3 "aussen"'
    n, code, out = case("news Titel mit < und \"", lambda b: edit(b, "news.json", m_news_text))
    ok &= code == 0
    print(("PASS" if code == 0 else "FAIL") + f" bleibt erlaubt: {n}")
    print("ALLE OK" if ok else "FEHLER")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
