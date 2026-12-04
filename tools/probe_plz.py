# Probe: official Swiss locality directory (swisstopo) – locality names as used in postal addresses, e.g. «Kilchberg ZH».
import urllib.request, zipfile, io, csv
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
for u in ["https://data.geo.admin.ch/ch.swisstopo-vd.ortschaftenverzeichnis_plz/ortschaftenverzeichnis_plz/ortschaftenverzeichnis_plz_2056.csv.zip",
          "https://data.geo.admin.ch/ch.swisstopo-vd.ortschaftenverzeichnis_plz/ortschaftenverzeichnis_plz/ortschaftenverzeichnis_plz_4326.csv.zip"]:
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
        z = zipfile.ZipFile(io.BytesIO(b)); print("OK", u, z.namelist())
        n = [x for x in z.namelist() if x.endswith(".csv")][0]
        t = z.read(n).decode("utf-8-sig", "replace"); rows = list(csv.reader(io.StringIO(t), delimiter=";"))
        print("HEAD", rows[0]); [print("ROW", r) for r in rows[1:3]]
        zh = [r for r in rows if "ZH" in r]
        for key in ("Kilchberg", "Rüti", "Wald", "Illnau", "Wangen", "Egg", "Langnau", "Zürich"):
            print("ZH", key, sorted({(r[0], r[1]) for r in zh if r[0].startswith(key)})[:6])
        break
    except Exception as e:
        print("ERR", u, e)
