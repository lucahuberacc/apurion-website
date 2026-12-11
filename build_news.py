"""Bauprojekte je Gemeinde aus dem offenen Datensatz «Baugesuche im Kanton Zürich» (Statistisches Amt, täglich aktualisiert).
Schreibt data/news.json: je Gemeinde Zählwerte (90 Tage, 12 Monate, davon Wohnbau) und die neuesten Gesuche;
dazu für die Startseite die neuesten grösseren Wohnbauprojekte im Kanton.
Datenschutz: keine Namen (sind im Datensatz nicht enthalten), Hausnummern werden entfernt.
Für «Baugesuche in deiner Nähe» wird jede Adresse beim Bau einmal geokodiert (swisstopo) und nur auf ~100 m gerundet
gespeichert (Feld p = [Breite, Länge], 3 Nachkommastellen); der Cache enthält nur Hashes der Adressen, keine Adressen.
Zusätzlich je Gemeinde ein RSS-Feed data/rss/<BFS-Nr>.xml mit den wichtigen Gesuchen."""
import csv, io, json, re, os, hashlib, time, urllib.parse, urllib.request, datetime as dt
import news_history
from email.utils import format_datetime
from xml.sax.saxutils import escape as xesc

UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
CSV_URL = "https://daten.statistik.zh.ch/ogd/daten/ressourcen/KTZH_00002982_00006183.csv"
TODAY = dt.date.today()
res_src_url = "https://opendata.swiss/de/dataset/baugesuche-im-kanton-zurich"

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
# Bausteine für übersetzbare Schlagzeilen (die Seite setzt sie je Sprache zusammen; Originaltext bleibt deutsch)
NUM = {"ein": 1, "eine": 1, "einem": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwölf": 12}
BTYPES = [("defh", r"doppel-?einfamilienh\w*|doppelh\w*"), ("rh", r"reihen(einfamilien)?h\w*"), ("mfh", r"mehrfamilienh\w*|\bmfh\b"),
          ("efh", r"einfamilienh\w*|\befh\b"), ("wh", r"wohnh(aus|äuser)\w*|wohngebäude\w*|wohnbauten")]
def facts(d):
    dl = d.lower(); h = {}
    if re.search(r"ersatzneubau", dl): h["a"] = "replace"
    elif re.search(r"neubau|erstellung|errichtung", dl): h["a"] = "new"
    elif re.search(r"aufstockung", dl): h["a"] = "raise"
    elif re.search(r"umnutzung|zweckänderung", dl): h["a"] = "convert"
    elif re.search(r"abbruch|rückbau", dl): h["a"] = "demolish"
    elif re.search(r"umbau|sanierung|erneuerung|renovation", dl): h["a"] = "renovate"
    elif re.search(r"anbau|erweiterung", dl): h["a"] = "extend"
    if h.get("a") in ("new", "replace") and re.search(r"abbruch|rückbau", dl): h["d"] = 1
    seg = re.split(r"abbruch[^,;]*?(sowie|und)\s+neubau|neubau|ersatzneubau", dl)[-1] if h.get("a") in ("new", "replace") else dl
    bl = []
    for code, rx in BTYPES:
        m = re.search(r"(\d+|" + "|".join(NUM) + r")?\s*(neue[nr]?\s+)?(" + rx + r")", seg)
        if m:
            n = m.group(1); n = int(n) if n and n.isdigit() else NUM.get(n or "", 1)
            bl.append([n, code]); seg = seg.replace(m.group(0), " ")
    if bl: h["b"] = bl[:2]
    m = re.search(r"(\d+)\s*(neue\s+)?(wohnungen|whg\.?|wohneinheiten)", dl)
    if m: h["w"] = int(m.group(1))
    if re.search(r"tiefgarage|einstellhalle|unterniveaugarage", dl): h["g"] = 1
    m = re.search(r"(?i:(?:areal)?überbauung)\s+[«\"]?([A-ZÄÖÜ][\w'’ -]{2,30}?)[»\"]?(?=[,:;(]|\s+(?:mit|und|–|-)\b|$)", d)
    if m: h["n"] = m.group(1).strip()
    if re.search(r"mobilfunk|antenne", dl): h["o"] = "mobile"
    elif re.search(r"schul|kindergarten", dl): h["o"] = "school"
    elif re.search(r"gewerbe|büro|industrie|laden|verkauf", dl) and not bl: h["o"] = "commercial"
    elif re.search(r"strassen", dl): h["o"] = "road"
    return h
def street(s):
    s = re.sub(r"\s*\d+\s*[a-zA-Z]?(\s*[,/+-]\s*\d+\s*[a-zA-Z]?)*", "", s or "").strip(" ,;")
    return re.sub(r"\s{2,}", " ", s)[:60]

out, canton = {}, []
HIST = []
seen = set()
for r in rows:
    try:
        d = dt.date.fromisoformat((r.get("publicationDate") or "")[:10])
    except ValueError:
        continue
    age = (TODAY - d).days
    if age < 0:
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
    HIST.append({"b": b, "d": d, "k": k, "h": facts(desc), "key": key})  # whole source period, for data/news_history.json
    if age > 365:
        continue
    rel = relevant(desc, k)
    o = out.setdefault(b, {"n90": 0, "n365": 0, "w90": 0, "w365": 0, "r365": 0, "items": []})
    o["r365"] += rel
    o["n365"] += 1; o["w365"] += k == "wohnbau"
    if age <= 90:
        o["n90"] += 1; o["w90"] += k == "wohnbau"
    it = {"id": (r.get("id") or "").strip(), "r": rel, "h": facts(desc), "d": d.isoformat(), "k": k, "t": desc[:220], "s": street(r.get("projectLocation_address_street")),
          "z": (r.get("districtCadastre_relation_buildingZone") or "").strip()[:40], "f": (r.get("entryDeadline") or "")[:10],
          "_a": "{} {}, {} {}".format(street(r.get("projectLocation_address_street")), (r.get("projectLocation_address_houseNumber") or "").strip(),
                                       (r.get("projectLocation_address_swissZipCode") or "").strip(), (r.get("projectLocation_address_town") or "").strip())}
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

# --- Geokodierung (gerundet auf ~100 m), mit Cache nach Adress-Hash ---
GC_PATH = "data/geo_cache.json"
try:
    gcache = json.load(open(GC_PATH))
except Exception:
    gcache = {}
used, n_new, n_fail = set(), 0, 0
def geocode(addr):
    global n_new, n_fail
    if not re.search(r"\d", addr.split(",")[0]):  # ohne Hausnummer nur ungenau – nicht verorten
        return None
    h = hashlib.sha1(addr.lower().encode()).hexdigest()[:16]
    used.add(h)
    if h in gcache:
        return gcache[h] or None
    try:
        d = json.loads(get("https://api3.geo.admin.ch/rest/services/api/SearchServer?" + urllib.parse.urlencode(
            {"searchText": addr, "type": "locations", "origins": "address", "limit": 1, "sr": "4326"}), tries=2))
        a = (d.get("results") or [{}])[0].get("attrs") or {}
        st = addr.split(",")[0].rsplit(" ", 1)[0].lower()[:8]
        ok = a.get("lat") and st and st in re.sub(r"<[^>]*>", "", a.get("label", "")).lower()
        gcache[h] = [round(a["lat"], 3), round(a["lon"], 3)] if ok else 0
    except Exception as e:
        n_fail += 1; print("geocode failed", e); return None
    n_new += 1; time.sleep(0.05)
    return gcache[h] or None
for lst in [o["items"] for o in out.values()] + [canton[:8]]:
    for i in lst:
        if "_a" in i:
            p_ = geocode(i["_a"])
            if p_: i["p"] = p_
for o in out.values():
    for i in o["items"]: i.pop("_a", None)
for i in canton: i.pop("_a", None)
json.dump({k: v for k, v in gcache.items() if k in used}, open(GC_PATH, "w"), separators=(",", ":"), sort_keys=True)
print("geocoded new", n_new, "failed", n_fail, "cache", len(used), "with position", sum(1 for o in out.values() for i in o["items"] if "p" in i), "of", sum(len(o["items"]) for o in out.values()))

# --- RSS je Gemeinde: wichtige Gesuche, neueste zuerst; Datum = neuestes Gesuch (keine Änderung ohne neues Gesuch) ---
KL_DE = {"wohnbau": "Wohnbau", "umbau": "Umbau", "abbruch": "Abbruch", "energie": "Energie", "andere": "Weiteres"}
os.makedirs("data/rss", exist_ok=True)
for b, o in out.items():
    its = [i for i in o["items"] if i["r"]] or o["items"]
    def pd(d): return format_datetime(dt.datetime.fromisoformat(d + "T06:00:00+00:00"))
    xs = "".join("<item><title>{}</title><link>{}</link><guid isPermaLink=\"false\">{}</guid><pubDate>{}</pubDate><description>{}</description></item>".format(
        xesc(KL_DE.get(i["k"], "Baugesuch") + (": " + i["s"] if i["s"] else "") + " – " + i["t"][:90]),
        xesc("https://amtsblatt.zh.ch/api/v1/publications/{}/pdf".format(i["id"]) if i["id"] else res_src_url),
        xesc(i["id"] or i["d"] + i["t"][:30]), pd(i["d"]),
        xesc(i["t"] + (" (Zone: " + i["z"] + ")" if i["z"] else "") + (". Einsprachefrist bis " + i["f"] if i["f"] else ""))) for i in its)
    last = pd(max(i["d"] for i in its)) if its else pd(TODAY.isoformat())
    rss = ('<?xml version="1.0" encoding="UTF-8"?>\n<?xml-stylesheet type="text/xsl" href="rss.xsl"?>\n<rss version="2.0"><channel><title>{}</title><link>https://apurion.com/#gemeinde/{}</link>'
           '<description>{}</description><language>de-ch</language><lastBuildDate>{}</lastBuildDate>{}</channel></rss>\n').format(
        xesc("Baugesuche " + demo["m"][b]["n"] + " – apurion"), b,
        xesc("Wichtige Baugesuche aus dem Amtsblatt des Kantons Zürich (Statistisches Amt, offene Daten), aufbereitet von apurion.com"), last, xs)
    fp = "data/rss/{}.xml".format(b)
    if not os.path.exists(fp) or open(fp, encoding="utf-8").read() != rss:
        open(fp, "w", encoding="utf-8").write(rss)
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

# --- Monthly history and the «building activity» map layer (see news_history.py) ---
if HIST:
    H_PATH = "data/news_history.json"
    try:
        old_h = json.load(open(H_PATH, encoding="utf-8")).get("m", {})
    except Exception:
        old_h = {}
    first = min(r["d"] for r in HIST)
    hist = news_history.merge_history(old_h, news_history.month_rows(HIST), first, TODAY)
    news_history.write(H_PATH, {"updated": TODAY.isoformat(), "src": res["src"], "srcUrl": res["srcUrl"], "first": first.isoformat(),
        "note": "Applications are planned projects, not approved or completed buildings. p=1: month not fully covered.", "m": hist})
    try:
        stock = {b: v["dwellings"] for b, v in json.load(open("data/features.json"))["byBfs"].items() if v.get("dwellings")}
    except Exception as e:
        stock = {}; print("no dwelling stock", e)
    since = TODAY - dt.timedelta(days=365)
    act = news_history.activity([r for r in HIST if r["d"] >= since], stock)  # same window as w365 in news.json (age <= 365)
    news_history.write("data/build_activity.json", {"updated": TODAY.isoformat(), "src": res["src"], "srcUrl": res["srcUrl"],
        "stockSrc": "BFS, Gebäude- und Wohnungsregister (GWR), via data/features.json", "from": since.isoformat(),
        "to": TODAY.isoformat(), "m": act})
    print("history months", len({m for ms in hist.values() for m in ms}), "first", first, "activity", len(act))
ks = {}
for o in out.values():
    for i in o["items"]: ks[i["k"]] = ks.get(i["k"], 0) + 1
print("municipalities", len(out), "rows used", len(seen), "kinds shown", ks, "canton items", len(canton), "size", len(json.dumps(res)))
for i in canton[:8]: print("CANTON", i["d"], demo["m"][i["b"]]["n"], "|", i["t"][:120])
for b in ("118", "135", "261"):
    o = out.get(b);  print("M", b, o and {k: o[k] for k in ("n90", "n365", "w90", "w365")}, o and [x["k"] + ": " + x["t"][:80] + " | " + x["s"] for x in o["items"][:4]])
