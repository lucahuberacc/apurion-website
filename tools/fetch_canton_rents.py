"""Average monthly net rent in the canton of Zurich per year (BFS, structural survey).

Source: BFS, «Durchschnittlicher Mietpreis in Franken nach Zimmerzahl und Kanton» (je-d-09.03.03.01),
asset 36398431, XLSX, years 2000, 2003, 2010–2024. Licence OPEN-BY: free use, source must be cited.
Existing tenancies (Bestandesmieten), net rent without service charges, survey estimate.

Writes data/rents_canton.json {src, url, asset, years: {YYYY: {"total": CHF, "r4": CHF}}} for canton Zurich, plus
"cantons": {YYYY: {canton: CHF}}, the 4-room average of every canton shown on the site and of Switzerland ("ch"),
for the newest years (comparison in rechnung.js).
The script is defensive: it prints the sheet layout and keeps the previous file when parsing fails.
BFS gives a new asset number when a new edition appears; the old URL keeps the old edition, so ASSET must be
updated by hand once a year (the asset page says «neuere Version»)."""
import io, json, os, re, sys, urllib.request

ASSET = "36398431"
URL = f"https://dam-api.bfs.admin.ch/hub/api/dam/assets/{ASSET}/master"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "rents_canton.json")
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}


CANTONS = {"zh": "Zürich", "ag": "Aargau", "bl": "Basel-Landschaft", "ge": "Genf", "tg": "Thurgau", "ch": "Schweiz"}
CANTONS_FROM = 2023                       # year of the municipal rents (meta.rent.period) and later


def num(v):
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace("'", "").replace("’", "").strip())
    except ValueError:
        return None


def parse(wb):
    years, cantons = {}, {}
    for ws in wb.worksheets:
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        print("SHEET", repr(ws.title), "rows", len(rows))
        for r in rows[:12]:
            print("   ", [c for c in r[:10]])
        # year: from the sheet title, else from the first rows
        m = re.search(r"(19|20)\d\d", ws.title or "")
        yr = m.group(0) if m else None
        if not yr:
            for r in rows[:6]:
                for c in r:
                    m = re.search(r"\b(19|20)\d\d\b", str(c or ""))
                    if m:
                        yr = m.group(0); break
                if yr:
                    break
        # header row: the one that contains «Total»/«Insgesamt»
        hdr = None
        for i, r in enumerate(rows[:20]):
            if any(re.fullmatch(r"\s*(total|insgesamt)\s*", str(c or ""), re.I) for c in r):
                hdr = i; break
        zh = next((r for r in rows if any(str(c or "").strip() in ("Zürich", "Zuerich") for c in r[:3])), None)
        if hdr is None or zh is None or not yr:
            print("  -> skipped (year", yr, "header", hdr, "zh", zh is not None, ")")
            continue
        h = [str(c or "").strip().lower() for c in rows[hdr]]
        ti = next(i for i, c in enumerate(h) if c in ("total", "insgesamt"))
        r4 = next((i for i, c in enumerate(h) if re.match(r"^4\b", c) or c.startswith("4 zimmer") or c.startswith("4-zimmer")), None)
        tot, v4 = num(zh[ti]), num(zh[r4]) if r4 is not None else None
        if tot:
            years[yr] = {"total": round(tot), **({"r4": round(v4)} if v4 else {})}
            print("  ->", yr, years[yr])
        if r4 is not None and int(yr) >= CANTONS_FROM:
            by = {str(r[0] or "").strip(): num(r[r4]) for r in rows[hdr + 1:] if r}
            row = {k: round(by[n]) for k, n in CANTONS.items() if by.get(n)}
            if len(row) == len(CANTONS):
                cantons[yr] = row
    return years, cantons


def main():
    try:
        import openpyxl
    except ImportError:
        sys.exit("openpyxl missing")
    raw = urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=120).read()
    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    years, cantons = parse(wb)
    if len(years) < 5:
        sys.exit(f"too few years parsed ({len(years)}), keeping the previous file")
    if not cantons:
        sys.exit("no canton comparison parsed, keeping the previous file")
    json.dump({"src": "BFS, Strukturerhebung: durchschnittlicher monatlicher Nettomietpreis nach Kanton (je-d-09.03.03.01)",
               "url": f"https://www.bfs.admin.ch/asset/de/{ASSET}", "asset": ASSET, "canton": "ZH",
               "years": dict(sorted(years.items())), "cantons": dict(sorted(cantons.items()))}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("written", OUT, sorted(years))


if __name__ == "__main__":
    main()
