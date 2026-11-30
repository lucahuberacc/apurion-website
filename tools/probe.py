"""Temporary probe: inspects candidate data sources from the Actions runner."""
import json, urllib.request, urllib.parse, subprocess, ssl
UA = {"User-Agent": "apurion-data-bot/1.0"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8-sig", errors="replace")
for q in ['title:Gesamtsteuerfuss', 'title:"Anteil GK"', 'title:Steuerfüsse']:
    r = json.loads(get("https://ckan.opendata.swiss/api/3/action/package_search?rows=20&q=" + urllib.parse.quote(q)))["result"]
    print("=====", q, r["count"])
    for p in r["results"]:
        print(" ", p["name"], "|", (p["title"].get("de") if isinstance(p["title"], dict) else p["title"]), "|", [(x.get("format"), x.get("download_url") or x.get("url")) for x in p["resources"]][:3])
print("===== curl test")
for u in ["https://www.web.statistik.zh.ch/ogd/data/KANTON_ZUERICH_88.csv", "https://www.web.statistik.zh.ch/ogd/data/steuerfuesse/kanton_zuerich_stf_timeseries.csv"]:
    out = subprocess.run(["curl", "-sS", "-m", "30", u], capture_output=True, text=True)
    lines = out.stdout.splitlines()
    print(u, "rc", out.returncode, out.stderr[:200], "rows", len(lines))
    for l in lines[:3] + [x for x in lines if "Adliswil" in x][-3:]:
        print("   |", l[:300])
print("===== cert chain")
print(subprocess.run("echo | openssl s_client -connect www.web.statistik.zh.ch:443 -servername www.web.statistik.zh.ch 2>/dev/null | grep -E 's:|i:'", shell=True, capture_output=True, text=True).stdout)
