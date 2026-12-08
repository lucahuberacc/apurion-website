# Probe: Stadt Zürich publishes median sale prices of condominiums per flat AND per m2 of floor area.
# Used as a calibration check for estimating m2 prices from the building register (GWR) elsewhere.
import json, urllib.request, urllib.parse, csv, io

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
API = "https://ckan.opendata.swiss/api/3/action/"

def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read().decode("utf-8-sig", "replace")

q = urllib.parse.urlencode({"q": "Verkaufspreise Quadratmeter Wohnungsfläche Stockwerkeigentum", "rows": 20})
res = json.loads(get(API + "package_search?" + q))["result"]["results"]
for pkg in res:
    t = pkg.get("title"); t = t.get("de") if isinstance(t, dict) else t
    org = (pkg.get("organization") or {}).get("name")
    print("\nDATASET", pkg.get("name"), "|", t, "|", org, "| license:", pkg.get("license_title") or pkg.get("license_id"))
    if "stockwerkeigentum" not in (t or "").lower():
        continue
    for r in pkg.get("resources", []):
        url = r.get("download_url") or r.get("url") or ""
        if not url.lower().endswith(".csv"):
            continue
        print("  CSV", url)
        try:
            raw = get(url)
        except Exception as e:
            print("  ERR", e); continue
        hdr = raw.split("\n", 1)[0]; d = max((",", ";", "\t"), key=hdr.count)
        rows = list(csv.DictReader(io.StringIO(raw), delimiter=d))
        print("  ROWS", len(rows), "COLUMNS", list(rows[0].keys()))
        for c in rows[0].keys():
            vals = {x.get(c) for x in rows}
            if len(vals) <= 25:
                print("  VALUES", c, sorted(v for v in vals if v)[:25])
        print("  LAST", rows[-3:])
