"""Probe: Erreichbarkeit der Maturitätsquote (Bildungsstatistik) und des Ausländeranteils (Statistisches Amt). Nur lesen und ausgeben."""
import urllib.request
P = "/basicapi/ogd/data_gymnasiale_maturitaetsquote_gebiete"
for u in ("https://www.bista.zh.ch" + P, "https://bista.zh.ch" + P, "http://www.bista.zh.ch" + P, "https://pub.bista.zh.ch" + P, "https://www.web.statistik.zh.ch/ogd/data/KANTON_ZUERICH_205.csv", "https://www.web.statistik.zh.ch/ogd/daten/zhweb.json"):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (apurion.com open data)"}), timeout=90) as f: t = f.read().decode("utf-8", "replace")
        L = t.splitlines(); print("DATEI", u, len(t), len(L))
        if u.endswith("json"):
            i = t.lower().find("maturit"); print("ZEILE", t[max(0, i - 300):i + 1500].replace("\n", " "))
        else:
            for x in L[:4] + L[-3:]: print("ZEILE", x[:300])
    except Exception as e: print("FEHLER", u, repr(e))
