# Probe: list the resources of the open dataset "Baugesuche im Kanton Zürich" and show the columns of the CSV.
import json, urllib.request, csv, io
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
pk = json.loads(get("https://ckan.opendata.swiss/api/3/action/package_show?id=baugesuche-im-kanton-zurich"))["result"]
for r in pk["resources"]:
    print("RES", r.get("format"), "|", (r.get("title") or {}).get("de"), "|", r.get("download_url") or r.get("url"))
print("DESC", json.dumps(pk.get("description", {}).get("de", ""), ensure_ascii=False)[:3000])
csvr = [r for r in pk["resources"] if (r.get("format") or "").upper() == "CSV"][0]
raw = get(csvr.get("download_url") or csvr["url"])
print("BYTES", len(raw))
txt = raw.decode("utf-8-sig", errors="replace")
rows = list(csv.reader(io.StringIO(txt), delimiter=";" if txt[:2000].count(";") > txt[:2000].count(",") else ","))
print("HEADER", rows[0]); print("NROWS", len(rows))
for r in rows[1:4] + rows[-3:]:
    print("ROW", json.dumps(dict(zip(rows[0], r)), ensure_ascii=False)[:1500])
