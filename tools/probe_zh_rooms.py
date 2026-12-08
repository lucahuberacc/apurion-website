# Probe: does the Zürich price dataset (KTZH_00003158) split apartment prices by number of rooms or size,
# and at which geographic level? Prints resources, columns and the distinct values of descriptive columns.
import json, urllib.request, csv, io

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
API = "https://ckan.opendata.swiss/api/3/action/package_show?id="

def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read().decode("utf-8-sig", "replace")

for ds in ("immobilienpreise-im-kanton-zurich",):
    pkg = json.loads(get(API + ds))["result"]
    print("DATASET", ds, "| license:", pkg.get("license_title") or pkg.get("license_id"))
    for res in pkg.get("resources", []):
        url = res.get("download_url") or res.get("url") or ""
        t = res.get("title"); t = t.get("de") if isinstance(t, dict) else t
        print("\nRESOURCE", t, "|", res.get("format"), "|", url)
        if not url.lower().endswith(".csv"):
            continue
        try:
            raw = get(url)
        except Exception as e:
            print("  ERR", e); continue
        hdr = raw.split("\n", 1)[0]; d = max((",", ";", "\t"), key=hdr.count)
        rows = list(csv.DictReader(io.StringIO(raw), delimiter=d))
        print("  ROWS", len(rows), "COLUMNS", list(rows[0].keys()))
        for c in rows[0].keys():
            vals = {r.get(c) for r in rows}
            if len(vals) <= 40:
                print("  VALUES", c, sorted(v for v in vals if v is not None)[:40])
        # show rows for Rüti (118) in the latest year, all dimensions
        bfs_col = next((c for c in rows[0] if "number" in c.lower() or "bfs" in c.lower()), None)
        if bfs_col:
            yrs = sorted({r.get("jahr") or r.get("Jahr") or "" for r in rows})
            for r in rows:
                if r.get(bfs_col) == "118" and (r.get("jahr") or r.get("Jahr")) == yrs[-1]:
                    print("  RUETI", r)
