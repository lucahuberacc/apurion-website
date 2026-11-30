"""Temporary probe: inspects candidate data sources from the Actions runner."""
import json, re, ssl, subprocess, urllib.parse, urllib.request

UA = {"User-Agent": "apurion-data-bot/1.0"}


def get(u, ctx=None):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60, context=ctx) as r:
        return r.read().decode("utf-8-sig", errors="replace")


for q in ["Güteklasse", "Steuerfuss", "Gemeindeporträt"]:
    r = json.loads(get("https://ckan.opendata.swiss/api/3/action/package_search?rows=30&fq=organization:statistisches-amt-kanton-zuerich&q=" + urllib.parse.quote(q)))["result"]
    print("=====", q, r["count"])
    for p in r["results"]:
        t = p["title"].get("de") if isinstance(p["title"], dict) else p["title"]
        print(" ", p["name"], "|", t, "|", [(x.get("format"), x.get("download_url") or x.get("url")) for x in p["resources"]][:2])

# The server omits its DigiCert intermediate certificate. Fetch it from the leaf's AIA URL
# and verify normally against the system roots.
txt = subprocess.run("echo | openssl s_client -connect www.web.statistik.zh.ch:443 -servername www.web.statistik.zh.ch 2>/dev/null | openssl x509 -noout -text",
                     shell=True, capture_output=True, text=True).stdout
m = re.search(r"CA Issuers - URI:(\S+)", txt)
ctx = ssl.create_default_context()
if m:
    der = urllib.request.urlopen(m.group(1), timeout=30).read()
    ctx.load_verify_locations(cadata=ssl.DER_cert_to_PEM_cert(der))
    print("===== intermediate from", m.group(1))

for u in ["https://www.web.statistik.zh.ch/ogd/data/KANTON_ZUERICH_88.csv",
          "https://www.web.statistik.zh.ch/ogd/data/steuerfuesse/kanton_zuerich_stf_timeseries.csv",
          "https://www.web.statistik.zh.ch/ogd/data/steuerfuesse/kanton_zuerich_stf_aktuell.csv",
          "https://www.web.statistik.zh.ch/ogd/data/KANTON_ZUERICH_389.csv"]:
    try:
        lines = get(u, ctx).splitlines()
        print("=====", u, "rows", len(lines))
        for l in lines[:3] + [x for x in lines if "Adliswil" in x][-3:]:
            print("   |", l[:350])
    except Exception as e:
        print("=====", u, "ERROR", e)
