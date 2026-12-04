"""Bauprojekte je Gemeinde aus dem offenen Datensatz «Baugesuche im Kanton Zürich» (Statistisches Amt, täglich aktualisiert).
Schreibt data/news.json: je Gemeinde Zählwerte (90 Tage, 12 Monate, davon Wohnbau) und die neuesten Gesuche;
dazu für die Startseite die neuesten grösseren Wohnbauprojekte im Kanton.
Datenschutz: keine Namen (sind im Datensatz nicht enthalten), Hausnummern werden entfernt."""
import csv, io, json, re, urllib.request, datetime as dt

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
CSV_URL = "https://daten.statistik.zh.ch/ogd/daten/ressourcen/KTZH_00002982_00006183.csv"
TODAY = dt.date.today()

def get(u, tries=4):
    import time
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read()
        except Exception as e:  # Server des Kantons antwortet gelegentlich langsam
            if i == tries - 1: raise
            print("retry", i + 1, e); time.sleep(20 * (i + 1))

raw = get(CSV_URL).decode("utf-8-sig", errors="replace")
rows = list(csv.DictReader(io.StringIO(raw), delimiter=";" if raw[:3000].count(";") > raw[:3000].count(",") else ","))
demo = json.load(open("data/demo.json"))
names = {m["n"]: b for b, m in demo["m"].items()}
norm = lambda s: re.sub(r"\s*\((zh|ZH)\)$", "", (s or "").strip())

HOUSE = re.compile(r"\bmfh\b|\befh\b|mehrfamilien|einfamilien|doppeleinfamilien|reihen(einfamilien)?h|wohnh(aus|äuser)|wohnungen|wohnüberbauung|arealüberbauung|überbauung|wohnsiedlung|terrassenh|zweifamilien|wohn- und gesch", re.I)
NEW = re.compile(r"neubau|ersatzneubau|erstellung|arealüberbauung|errichtung|aufstockung", re.I)
BIG = re.compile(r"arealüberbauung|überbauung|siedlung|mehrfamilienh(äuser|ausüberbauung)|(\d{2,})\s*(wohnungen|whg)", re.I)
ENERGY = re.compile(r"wärmepumpe|photovoltaik|solar|pv-anlage|erdsonde|fernwärme|heizung|ladestation", re.I)
def kind(d):
    newbuild = re.search(r"neubau|ersatzneubau|erstellung|errichtung|aufstockung", d, re.I)
    if ENERGY.search(d[:60]) and not newbuild: return "energie"
    if re.search(r"projektänderung|änderung", d[:40], re.I) and not newbuild: return "umbau"
    if re.search(r"abbruch|rückbau", d, re.I) and not newbuild: return "abbruch"
    if re.search(r"erneuerung|sanierung|umbau|renovation", d, re.I) and not newbuild: return "umbau"
    if HOUSE.search(d) and (newbuild or NEW.search(d)): return "wohnbau"
    if ENERGY.search(d): return "energie"
    if re.search(r"umbau|anbau|sanierung|renovation|erweiterung|umnutzung|ausbau", d, re.I): return "umbau"
    return "andere"
# Was Käufer interessiert: neue Wohnungen, Abbrüche, grössere Umbauten, öffentliche Bauten, Mobilfunk, Gewerbe.
# Kleine private Vorhaben (Bad, Küche, Fenster, Pergola, Wärmepumpe …) gelten als «weniger wichtig».
IMPORTANT = re.compile(r"mehrfamilien|\bmfh\b|wohnungen|aufstockung|umnutzung|überbauung|siedlung|areal|gestaltungsplan|schul|kindergarten|hort\b|alters|pflege|spital|"
                       r"strassen|bahnhof|haltestelle|zentrum|gewerbe|industrie|büro|verkauf|laden|hotel|restaurant|mobilfunk|antenne|sendeanlage|"
                       r"park\b|sportanlage|turnhalle|schwimm|kirche|gemeindehaus|feuerwehr|werkhof|parkhaus|tiefgarage für \d{2,}", re.I)
def relevant(d, k):
    return 1 if k in ("wohnbau", "abbruch") or IMPORTANT.search(d) else 0
def street(s):
    s = re.sub(r"\s*\d+\s*[a-zA-Z]?(\s*[,/+-]\s*\d+\s*[a-zA-Z]?)*", "", s or "").strip(" ,;")
    return re.sub(r"\s{2,}", " ", s)[:60]

out, canton = {}, []
seen = set()
for r in rows:
    try:
        d = dt.date.fromisoformat((r.get("publicationDate") or "")[:10])
    except ValueError:
        continue
    age = (TODAY - d).days
    if age < 0 or age > 365:
        continue
    b = (r.get("bfs_nr") or "").strip()
    if not b or b not in demo["m"]:
        b = names.get(norm(r.get("municipality_name")) or norm(r.get("projectLocation_address_town")))
    if not b:
        continue
    key = r.get("publicationNumber") or r.get("id")
    if key in seen:
        continue
    seen.add(key)
    desc = re.sub(r"\s+", " ", (r.get("projectDescription") or "")).strip()
    # interne Gebäude- und Versicherungsnummern weglassen
    desc = re.sub(r",?\s*((beim|bei|am)\s+)?(Gebäude\s+)?(Assek\.?|Vers\.?|Inv\.?|Versicherungs|Gebäudeversicherungs)[\s.-]*(Nrn?|nummer)\.?\s*[\d\s/,.a-z-]*(n\.\s?v\.)?", "", desc, flags=re.I).strip(" ,;")
    desc = re.sub(r"\s+,", ",", re.sub(r"\(\s*\)", "", desc)).strip(" ,;")
    k = kind(desc)
    rel = relevant(desc, k)
    o = out.setdefault(b, {"n90": 0, "n365": 0, "w90": 0, "w365": 0, "r365": 0, "items": []})
    o["r365"] += rel
    o["n365"] += 1; o["w365"] += k == "wohnbau"
    if age <= 90:
        o["n90"] += 1; o["w90"] += k == "wohnbau"
    it = {"id": (r.get("id") or "").strip(), "r": rel, "d": d.isoformat(), "k": k, "t": desc[:220], "s": street(r.get("projectLocation_address_street")),
          "z": (r.get("districtCadastre_relation_buildingZone") or "").strip()[:40], "f": (r.get("entryDeadline") or "")[:10]}
    o["items"].append(it)
    head = desc[:110]
    if k == "wohnbau" and BIG.search(desc) and HOUSE.search(head) and re.search(r"neubau|ersatzneubau|überbauung|erstellung", head, re.I) and age <= 60:
        canton.append(dict(it, b=b))

for o in out.values():  # neueste zuerst; dieselbe Publikation mehrfach (Projektänderung) nur einmal; kleine Energie-/Sonstige zuletzt
    items, keys = [], set()
    for i in sorted(o["items"], key=lambda i: i["d"], reverse=True):
        k2 = (i["t"][:60].lower(), i["s"])
        if k2 in keys: continue
        keys.add(k2); items.append(i)
    o["items"] = ([i for i in items if i["r"]][:8] + [i for i in items if not i["r"]][:4])
    o["items"].sort(key=lambda i: i["d"], reverse=True)
canton.sort(key=lambda i: i["d"], reverse=True)
# Ortsname laut amtlichem Ortschaftenverzeichnis (swisstopo), z. B. «Kilchberg ZH» – so benennen auch die Immobilienportale ihre Orte
import zipfile
names = {}
try:
    zb = get("https://data.geo.admin.ch/ch.swisstopo-vd.ortschaftenverzeichnis_plz/ortschaftenverzeichnis_plz/ortschaftenverzeichnis_plz_2056.csv.zip")
    zf = zipfile.ZipFile(io.BytesIO(zb)); fn = [x for x in zf.namelist() if x.endswith(".csv")][0]
    loc = {}
    for row in csv.DictReader(io.StringIO(zf.read(fn).decode("utf-8-sig", "replace")), delimiter=";"):
        if row.get("Kantonskürzel") != "ZH": continue
        share = float((row.get("Adressenanteil") or "0").replace("%", "").strip() or 0)
        loc.setdefault(row["BFS-Nr"], {}); n_ = row["Ortschaftsname"]; loc[row["BFS-Nr"]][n_] = loc[row["BFS-Nr"]].get(n_, 0) + share
    for b in demo["m"]:
        cand = sorted((loc.get(b) or {}).items(), key=lambda x: -x[1])
        if not cand: continue
        parts = [re.sub(r"[^a-zäöü]", "", x.lower())[:5] for x in demo["m"][b]["n"].split()[0].split("-")]
        # Ortschaft, deren Name einen Teil des Gemeindenamens enthält; bei mehreren die mit dem grössten Adressanteil
        pick = next((n_ for n_, _ in cand if any(p_ and p_ in re.sub(r"[^a-zäöü]", "", n_.lower()) for p_ in parts)), cand[0][0])
        names[b] = pick
except Exception as e:
    print("no locality directory", e)
res = {"updated": TODAY.isoformat(), "src": "Statistisches Amt des Kantons Zürich: Baugesuche im Kanton Zürich (aus dem Amtsblatt), täglich aktualisiert",
       "srcUrl": "https://opendata.swiss/de/dataset/baugesuche-im-kanton-zurich",
       "mapUrl": "https://daten.statistik.zh.ch/ogd/daten/ressourcen/KTZH_00002982_00006543.html",
       "m": out, "canton": canton[:8], "names": names,
       "total30": sum(1 for r in rows if (r.get("publicationDate") or "")[:10] >= (TODAY - dt.timedelta(days=30)).isoformat())}
json.dump(res, open("data/news.json", "w"), ensure_ascii=False, separators=(",", ":"))
ks = {}
for o in out.values():
    for i in o["items"]: ks[i["k"]] = ks.get(i["k"], 0) + 1
print("municipalities", len(out), "rows used", len(seen), "kinds shown", ks, "canton items", len(canton), "size", len(json.dumps(res)))
for i in canton[:8]: print("CANTON", i["d"], demo["m"][i["b"]]["n"], "|", i["t"][:120])
for b in ("118", "135", "261"):
    o = out.get(b);  print("M", b, o and {k: o[k] for k in ("n90", "n365", "w90", "w365")}, o and [x["k"] + ": " + x["t"][:80] + " | " + x["s"] for x in o["items"][:4]])
