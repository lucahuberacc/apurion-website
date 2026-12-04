# Probe: BFS «Statistik der Schweizer Städte» – average monthly net rent per city: which Zurich municipalities, which room sizes, which period?
import urllib.request, csv, io, json
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)", "Accept": "application/vnd.sdmx.data+csv;version=1.0.0"}
u = "https://disseminate.stats.swiss/rest/data/CH1.SSV,DF_SSV_BUILD_HOUSING_OC,/all?format=csvfilewithlabels"
t = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read().decode("utf-8", "replace")
rows = list(csv.DictReader(io.StringIO(t)))
print("COLS", list(rows[0].keys()))
codes = sorted({(r["SSV_BUILD_HOUSING_OC"], r["Bewohnte Wohnungen"]) for r in rows}); print("CODES", codes)
print("PERIODS", sorted({r["PERIOD"] for r in rows}))
demo = json.load(open("data/demo.json"))["m"]
zh = {}
for r in rows:
    b = r["SSV_SWISS_CITY"]
    if b in demo and r["SSV_BUILD_HOUSING_OC"].startswith("bew_woh_loy") and r["STATISTICAL_OPERATION"] == "OBS" and r["OBS_VALUE"]:
        zh.setdefault(b, {})[r["SSV_BUILD_HOUSING_OC"] + "@" + r["PERIOD"]] = r["OBS_VALUE"]
print("ZH cities with rent", len(zh))
for b, v in sorted(zh.items(), key=lambda x: demo[x[0]]["n"]): print("ZH", demo[b]["n"], v)
