# Probe: BFS dataflow "inhabited dwellings by occupant type and average monthly net rent" – is there a municipality breakdown?
import urllib.request, re
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
def get(u, acc=None):
    h = dict(UA)
    if acc: h["Accept"] = acc
    return urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=120).read().decode("utf-8", "replace")
base = "https://disseminate.stats.swiss/rest"
for u in [f"{base}/dataflow/CH1.SSV/DF_SSV_BUILD_HOUSING_OC/latest?references=all&detail=referencepartial",
          f"{base}/dataflow/CH1.SSV/DF_SSV_BUILD_HOUSING_OC/latest?references=datastructure"]:
    try:
        t = get(u, "application/vnd.sdmx.structure+xml;version=2.1"); print("OK", u, len(t))
        dims = re.findall(r'<structure:Dimension [^>]*id="([^"]+)"', t); print("DIMS", dims)
        cls = re.findall(r'<structure:Codelist [^>]*id="([^"]+)"', t); print("CODELISTS", cls[:20])
        for cl in cls:
            seg = t.split(f'id="{cl}"', 1)[1].split("</structure:Codelist>", 1)[0]
            codes = re.findall(r'<structure:Code id="([^"]+)"', seg)
            names = re.findall(r'<common:Name xml:lang="de">([^<]+)<', seg)
            print("CL", cl, len(codes), codes[:8], names[:6])
        break
    except Exception as e: print("ERR", u, e)
try:
    t = get(f"{base}/data/CH1.SSV,DF_SSV_BUILD_HOUSING_OC,/all?lastNObservations=1&format=csvfilewithlabels", "application/vnd.sdmx.data+csv;version=1.0.0")
    lines = t.splitlines(); print("DATA rows", len(lines)); [print("ROW", l[:300]) for l in lines[:4]]
    zh = [l for l in lines if "Adliswil" in l or "Rüschlikon" in l]; [print("ZH", l[:300]) for l in zh[:6]]
except Exception as e: print("ERR data", e)
