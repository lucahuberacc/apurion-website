"""Durchschnittliche monatliche Nettomiete (3 und 4 Zimmer) je Stadt aus der BFS-Publikation
«Statistik der Schweizer Städte» (Strukturerhebung; alle bestehenden Mietverhältnisse).
Offene Daten (opendata.swiss, Nutzung mit Quellenangabe). Schreibt data/rents.json für die Zürcher und data/rents_ag.json für die Aargauer Gemeinden."""
import urllib.request, csv, io, json, time
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)", "Accept": "application/vnd.sdmx.data+csv;version=1.0.0"}
URL = "https://disseminate.stats.swiss/rest/data/CH1.SSV,DF_SSV_BUILD_HOUSING_OC,/all?format=csvfilewithlabels"
for i in range(4):
    try:
        t = urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=180).read().decode("utf-8", "replace"); break
    except Exception as e:
        if i == 3: raise
        print("retry", e); time.sleep(20 * (i + 1))
demo = json.load(open("data/demo.json"))["m"]
ag = {b for b, v in json.load(open("data/features_ch.json"))["byBfs"].items() if v.get("canton") == "ag"}   # Aargau, gleiche Quelle (Luca 31.12.2026)
out, period = {}, set()
for r in csv.DictReader(io.StringIO(t)):
    b, code = r["SSV_SWISS_CITY"], r["SSV_BUILD_HOUSING_OC"]
    if b not in demo and b not in ag or code not in ("bew_woh_loy_chf_3z", "bew_woh_loy_chf_4z") or not r["OBS_VALUE"]:
        continue
    k = "r3" if code.endswith("3z") else "r4"
    o = out.setdefault(b, {})
    if r["STATISTICAL_OPERATION"] == "OBS": 
        o[k] = round(float(r["OBS_VALUE"])); period.add(r["PERIOD"])
        if r["OBS_STATUS"] and r["OBS_STATUS"] != "A": o[k + "s"] = r["OBS_STATUS"]   # A = normal, U = geringe Zuverlässigkeit
    elif r["STATISTICAL_OPERATION"] == "CI": o[k + "ci"] = round(float(r["OBS_VALUE"]))
out = {b: o for b, o in out.items() if "r4" in o or "r3" in o}
out_ag = {b: out.pop(b) for b in list(out) if b in ag}
res = {"source": "Bundesamt für Statistik, Statistik der Schweizer Städte: durchschnittlicher monatlicher Nettomietpreis (Strukturerhebung)",
       "url": "https://opendata.swiss/de/dataset/bewohnte-wohnungen-nach-bewohnertyp-und-durchschnittlicher-monatlicher-nettomiete1",
       "period": sorted(period)[-1] if period else None, "m": out}
json.dump(res, open("data/rents.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("rents for", len(out), "municipalities, period", res["period"], "Adliswil", out.get("131"))
if len(out_ag) >= 5:   # sonst bleibt die bisherige Datei
    json.dump({**res, "m": out_ag}, open("data/rents_ag.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("Aargau:", len(out_ag), out_ag)
