"""Swiss residential property price index (IMPI, BFS), quarterly, by municipality type.

Source: BFS, «Schweizerischer Wohnimmobilienpreisindex, IMPI – Indexwerte» (XLSX, sheet T2), base Q4 2019 = 100.
Columns: Wohneigentum total, Einfamilienhäuser (EFH) and Eigentumswohnungen (EGW), each for Switzerland and the five
BFS municipality types: 1 urban (large agglomeration), 2 urban (medium agglomeration), 3 urban (small or outside an
agglomeration), 4 intermediate, 5 rural. There is no index per municipality: apurion maps each municipality to its type
(features.json type9: 11/12/13 → 1/2/3, 2x → 4, 3x → 5).

Writes data/impi.json {src, url, asset, latest, q: {"Q3 2026": {"efh": [ch, t1..t5], "egw": [...]}, ...}}.
Defensive like fetch_canton_rents.py: prints the layout and keeps the previous file when parsing fails.
BFS gives every quarterly edition a new asset number. The script looks up the current one by the table's order number
(ORDER); ASSET is only the fallback when that lookup fails."""
import io, json, os, re, sys, urllib.request

ASSET = "36929507"   # fallback: Indexwerte Q1 2017 – Q3 2026
ORDER = "su-q-05.06.03.01.02"
API = "https://dam-api.bfs.admin.ch/hub/api/dam/assets"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "impi.json")
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}


def parse(wb):
    ws = wb["T2"] if "T2" in wb.sheetnames else wb.worksheets[0]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    grp = next((r for r in rows if r and "Einfamilienhäuser" in [str(c or "").strip() for c in r]), None)
    if grp is None:
        print("no group header row"); return {}
    g = [str(c or "").strip() for c in grp]
    efh, egw = g.index("Einfamilienhäuser"), g.index("Eigentumswohnungen")
    out = {}
    for r in rows:
        k = str(r[0] or "").strip()
        if re.fullmatch(r"Q[1-4] (19|20)\d\d", k):
            try:
                out[k] = {"efh": [round(float(r[efh + i]), 3) for i in range(6)], "egw": [round(float(r[egw + i]), 3) for i in range(6)]}
            except (TypeError, ValueError):
                print("skip row", k, r[:20])
    return out


MPI_ORDER = "cc-d-05.06.01.17"   # BFS LIK, Mietpreisindex auf allen Indexbasen (monthly, xlsx sheet MPI_m)
MPI_ASSET = "37071063"


def lookup(order, fallback):
    try:
        r = urllib.request.urlopen(urllib.request.Request(f"{API}?orderNr={order}&language=de", headers=UA), timeout=60)
        cur = [a["ids"]["damId"] for a in json.load(r).get("data", []) if a.get("bfs", {}).get("lifecycle", {}).get("code") == "CURRENT"]
        if cur:
            return str(max(cur))
    except Exception as e:
        print("asset lookup failed:", e)
    return fallback


def fetch_mpi(openpyxl):
    """Rent price index (existing tenancies, Switzerland), base Dec 2020 = 100, monthly (this base starts Dec 2020) → {"YYYY-MM": value}.
    Used to project rents (BFS level at a reference date) to the same quarter as the indexed prices."""
    asset = lookup(MPI_ORDER, MPI_ASSET)
    raw = urllib.request.urlopen(urllib.request.Request(f"{API}/{asset}/master", headers=UA), timeout=120).read()
    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    rows = [list(r) for r in wb["MPI_m"].iter_rows(values_only=True)]
    hdr = next(r for r in rows if r and str(r[0] or "").startswith("Datum"))
    col = next(i for i, c in enumerate(hdr) if hasattr(c, "year") and (c.year, c.month) == (2020, 12))
    out = {}
    for r in rows:
        d = r[0]
        if hasattr(d, "year") and isinstance(r[col], (int, float)):
            out[f"{d.year}-{d.month:02d}"] = r[col]
    print("mpi asset", asset, len(out), "months, last", max(out))
    return asset, out


def main():
    try:
        import openpyxl
    except ImportError:
        sys.exit("openpyxl missing")
    asset = lookup(ORDER, ASSET)
    print("asset", asset)
    raw = urllib.request.urlopen(urllib.request.Request(f"{API}/{asset}/master", headers=UA), timeout=120).read()
    q = parse(openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True))
    if len(q) < 20:
        sys.exit(f"too few quarters parsed ({len(q)}), keeping the previous file")
    try:
        mpi_asset, mpi = fetch_mpi(openpyxl)
    except Exception as e:
        print("mpi failed:", e)
        mpi_asset, mpi = None, (json.load(open(OUT)).get("mpi") if os.path.exists(OUT) else None)
    key = lambda k: (int(k[3:]), int(k[1]))
    latest = max(q, key=key)
    json.dump({"src": "BFS, Schweizerischer Wohnimmobilienpreisindex (IMPI), Indexwerte nach Gemeindetyp, Basis Q4 2019 = 100",
               "url": "https://statistik.admin.ch/de/themen/preise/immobilienpreise", "asset": asset, "latest": latest,
               "types": ["Schweiz", "Städtisch, grosse Agglomeration", "Städtisch, mittelgrosse Agglomeration",
                         "Städtisch, kleine oder ausserhalb Agglomeration", "Intermediär", "Ländlich"],
               "q": dict(sorted(q.items(), key=lambda kv: key(kv[0]))),
               "mpi_src": "BFS, Landesindex der Konsumentenpreise, Mietpreisindex (Schweiz), Basis Dezember 2020 = 100",
               "mpi_asset": mpi_asset, "mpi": mpi},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("written", OUT, len(q), "quarters, latest", latest)


if __name__ == "__main__":
    main()
