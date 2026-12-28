# Postcode and locality list for the search dropdowns (Luca 21.12.2026: type a postcode -> see the place, type a place -> autocomplete).
# Source: official Swiss locality directory with postcodes (Amtliches Ortschaftenverzeichnis, swisstopo / cadastral surveying),
# open data (OGD, free use with source attribution). One row per postcode, locality and municipality.
# Output data/plz.json: {"src","date","r":[[plz, locality, bfs, canton(, municipality)], ...]} sorted by postcode, locality;
# the municipality name is only given where it differs from the locality (needed when apurion still uses an older BFS number).
# A postcode that spans several municipalities keeps every municipality with at least MIN_SHARE of its addresses,
# plus always the largest one, so tiny slivers don't clutter the list.
import csv, io, json, re, urllib.request, zipfile, datetime

URL = "https://data.geo.admin.ch/ch.swisstopo-vd.ortschaftenverzeichnis_plz/ortschaftenverzeichnis_plz/ortschaftenverzeichnis_plz_4326.csv.zip"
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
MIN_SHARE = 10.0


def share(s):
    try:
        return float(str(s).replace("%", "").replace(",", ".").strip())
    except ValueError:
        return 0.0


def build(rows):
    best, gem = {}, {}
    for r in rows:
        try:
            plz, ort, bfs, kt = r["PLZ4"].strip(), r["Ortschaftsname"].strip(), int(r["BFS-Nr"]), r["Kantonskürzel"].strip()
            gem[bfs] = r["Gemeindename"].strip()
        except (KeyError, ValueError):
            continue
        if not re.fullmatch(r"\d{4}", plz) or not ort or not kt:
            continue
        k = (plz, ort, bfs)
        best[k] = max(best.get(k, (0, kt))[0], 0) + share(r.get("Adressenanteil")), kt
    top = {}
    for (plz, ort, bfs), (s, _) in best.items():
        if s > top.get((plz, ort), -1):
            top[(plz, ort)] = s
    out = [[plz, ort, bfs, kt] + ([gem[bfs]] if gem.get(bfs) and gem[bfs] != ort else [])
           for (plz, ort, bfs), (s, kt) in best.items() if s >= MIN_SHARE or s == top[(plz, ort)]]
    return sorted(out, key=lambda x: (x[0], x[1], x[2]))


def main():
    b = urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=120).read()
    z = zipfile.ZipFile(io.BytesIO(b))
    name = [n for n in z.namelist() if n.lower().endswith(".csv")][0]
    rows = list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig")), delimiter=";"))
    r = build(rows)
    if len(r) < 3000:
        raise SystemExit("too few rows: %d" % len(r))
    with open("data/plz.json", "w", encoding="utf-8") as f:
        json.dump({"src": "swisstopo, Amtliches Ortschaftenverzeichnis", "date": datetime.date.today().isoformat(), "r": r},
                  f, ensure_ascii=False, separators=(",", ":"))
    print("rows", len(r))


if __name__ == "__main__":
    main()
