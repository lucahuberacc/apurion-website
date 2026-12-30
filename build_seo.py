#!/usr/bin/env python3
"""Static, crawlable pages for search engines and AI assistants (Luca, 13.12.2026).

Writes, from files already in the repo (no network):
  de/immobilienpreise/index.html               list of all Zurich municipalities
  de/immobilienpreise/zh/<slug>/index.html     one page per Zurich municipality
  sitemap.xml
Only official figures go on these pages: median sale prices of flats and houses (Handänderungsstatistik
Kanton Zürich), tax rate, public-transport and car times. No model estimates (Aargau, CHF/m² from the
GWR route, value premium) – assistants quote numbers without their caveats.
Runs in the monthly data workflow after build_demo.py.
"""
import html, json, math, os, re, unicodedata
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://apurion.com"
BASE = "/de/immobilienpreise/"
SRC_PRICES = "https://opendata.swiss/de/dataset/immobilienpreise-im-kanton-zurich"
E = html.escape


ABBR = {"a.A.": "am Albis", "a.I.": "am Irchel", "a.S.": "am See", "a.d.L.": "an der Limmat", "a.d.Th.": "an der Thur"}


def slug(name):
    for k, v in ABBR.items():
        name = name.replace(k, v)
    s = name.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"\((zh|ag|sg|sz|tg)\)", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def num(v):
    return f"{int(round(v)):,}".replace(",", "’")


def chf(v):
    return "CHF " + f"{int(round(v)):,}".replace(",", "’")


def last(series):
    ys = sorted((y for y, v in (series or {}).items() if v), key=int)
    return (ys[-1], series[ys[-1]]) if ys else (None, None)


def centroid(geom):
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    ring = max((p[0] for p in polys), key=len)
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        f = x1 * y2 - x2 * y1
        a += f; cx += (x1 + x2) * f; cy += (y1 + y2) * f
    return cx / (3 * a), cy / (3 * a)


def km(a, b):
    return math.hypot((a[0] - b[0]) * 111.32 * math.cos(math.radians((a[1] + b[1]) / 2)), (a[1] - b[1]) * 110.57)


CSS = """:root{--bg:#F5F5F7;--card:#fff;--tx:#1d1d1f;--mu:#6e6e73;--li:#E3E3E8;--ac:#0071e3}
@media (prefers-color-scheme:dark){:root{--bg:#000;--card:#1C1C1E;--tx:#f5f5f7;--mu:#a1a1a6;--li:#2C2C2E;--ac:#2997ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:760px;margin:0 auto;padding:16px 16px 40px}a{color:var(--ac)}nav.bc{font-size:.85rem;color:var(--mu);margin:8px 0 18px}nav.bc a{color:inherit}
h1{font-size:clamp(1.7rem,6vw,2.4rem);line-height:1.1;letter-spacing:-.02em;margin:0 0 12px}h2{font-size:1.2rem;margin:28px 0 8px}
.lead{font-size:1.1rem}.card{background:var(--card);border-radius:16px;padding:14px 16px;margin:14px 0}.tw{padding:8px 6px}
dl{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px 16px;margin:0}dt{color:var(--mu)}dd{margin:0;font-weight:600;text-align:right}
.tw{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:.9rem;font-variant-numeric:tabular-nums}th,td{padding:6px 6px;border-bottom:1px solid var(--li);text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left;white-space:normal}td small{display:block;font-size:.75rem}th{white-space:normal}th{font-size:.85rem;color:var(--mu);font-weight:600}
.cta{display:inline-block;background:var(--ac);color:#fff;text-decoration:none;font-weight:600;border-radius:980px;padding:10px 18px;margin:6px 8px 6px 0}
.sec{background:none;color:var(--ac);border:1.5px solid var(--ac)}.mu,small{color:var(--mu)}footer{font-size:.85rem;color:var(--mu);margin-top:32px}"""


def page(title, desc, canon, body, ld, updated):
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website"><meta property="og:site_name" content="apurion"><meta property="og:locale" content="de_CH">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE}/icons/icon-512.png">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}</style>
<script data-goatcounter="https://apurion.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
</head>
<body>
<main>
{body}
<footer>Datenstand {E(updated)} · © 2026 apurion · <a href="{BASE}">Alle Zürcher Gemeinden</a> · <a href="/">Startseite</a> · <a href="mailto:info@apurion.com">info@apurion.com</a><br>Keine Finanzberatung. Zahlen ohne Gewähr; massgebend sind die genannten Quellen. Besuche werden anonym und ohne Cookies gezählt (GoatCounter).</footer>
</main>
</body>
</html>
"""


STATIM_PATH = "/de/kaufen-oder-erben-2025/"


def pct(a, b):
    return f"{100 * a / b:.0f} %"


def statim_page():
    """Kaufen oder erben? – BFS-Handänderungsstatistik (STATIM), erste Ausgabe 14.12.2026 (Luca, 14.12.2026: Top-Story).
    Zahlen aus data/statim.json; nur Werte aus der BFS-Mitteilung, keine eigenen Schätzungen."""
    p = os.path.join(HERE, "data", "statim.json")
    if not os.path.exists(p):
        return None
    d = json.load(open(p, encoding="utf-8"))
    c, ser, sh, ap = d["ch2025"], d["erbschaftCH"], d["erbAnteilKanton2025"], set(d.get("approx", []))
    yrs = sorted(ser, key=int)
    y0, y1 = yrs[0], yrs[-1]
    prov = d.get("provisional")
    canon = SITE + STATIM_PATH
    mx = max(ser.values())
    rows = "".join(f"<tr><td>{y}{' <small>provisorisch</small>' if y == prov else ''}</td><td>{num(ser[y])}</td>"
                   f"<td>{'' if y == y0 else ('%+.1f %%' % (100 * (ser[y] / ser[str(int(y) - 1)] - 1)))}</td></tr>" for y in reversed(yrs))
    krows = "".join(f"<tr><td>{'<b>' + E(k) + '</b>' if k == 'Zürich' else E(k)}</td><td>{'≈ ' if k in ap else ''}{v} %</td></tr>"
                    for k, v in sorted(sh.items(), key=lambda kv: -kv[1]))
    obj = d.get("erbAnteilObjekt2025") or {}
    title = f"Kaufen oder erben? Jede vierte Immobilie wird vererbt ({y1}) | apurion"
    desc = (f"{y1} wechselten in der Schweiz {num(c['total'])} Gebäude und Stockwerkeinheiten den Besitzer: {num(c['kauf'])} Käufe, "
            f"{num(c['erbschaft'])} Erbschaften. Im Kanton Zürich ist fast jede dritte Handänderung eine Erbschaft. Neue BFS-Statistik.")
    body = f"""<nav class="bc"><a href="/">apurion</a> › Kaufen oder erben?</nav>
<h1>Kaufen oder erben? Jede vierte Immobilie in der Schweiz wird vererbt</h1>
<p class="lead">{y1} wechselten in der Schweiz <b>{num(c['total'])}</b> Gebäude und Stockwerkeinheiten den Besitzer. <b>{num(c['kauf'])}</b> davon wurden gekauft ({pct(c['kauf'], c['total'])}), <b>{num(c['erbschaft'])}</b> vererbt ({pct(c['erbschaft'], c['total'])}). Das zeigt die neue Immobilien-Handänderungsstatistik des Bundesamts für Statistik, die am 14. Dezember 2026 zum ersten Mal erschienen ist.</p>
<div class="card"><dl>
<dt>Handänderungen {y1}</dt><dd>{num(c['total'])}</dd>
<dt>Kauf</dt><dd>{num(c['kauf'])} · {pct(c['kauf'], c['total'])}</dd>
<dt>Erbschaft</dt><dd>{num(c['erbschaft'])} · {pct(c['erbschaft'], c['total'])}</dd>
<dt>Schenkung und Tausch</dt><dd>{num(c['schenkungTausch'])} · {pct(c['schenkungTausch'], c['total'])}</dd>
<dt>Erbschaften {y1} gegenüber {y0}</dt><dd>{'%+.0f %%' % (100 * (ser[y1] / ser[y0] - 1))}</dd>
</dl></div>
<h2>Kanton Zürich: fast jede dritte Handänderung ist eine Erbschaft</h2>
<p>Im Kanton Zürich waren {y1} <b>{sh.get('Zürich')} %</b> der Handänderungen Erbschaften – deutlich mehr als im Schweizer Schnitt. Am höchsten ist der Anteil in Zug und Graubünden, am tiefsten in Nidwalden und im Wallis, wo besonders viel gekauft wird.{(' Bei Einfamilienhäusern liegt der Erbanteil schweizweit bei ' + str(obj['Einfamilienhaus']) + ' %, bei Stockwerkeigentum bei ' + str(obj['Stockwerkeigentum']) + ' %.') if obj.get('Einfamilienhaus') and obj.get('Stockwerkeigentum') else ''}</p>
<div class="card tw"><table><thead><tr><th>Kanton</th><th>Anteil Erbschaften {y1}</th></tr></thead><tbody>{krows}</tbody></table>
<p><small>Anteil an allen Handänderungen. Hier nur Kantone, deren Wert in der ersten Veröffentlichung genannt wurde; ≈ = gerundet («jede dritte»).</small></p></div>
<p>Für Kaufinteressierte heisst das: Ein grosser Teil der Häuser und Wohnungen wechselt den Besitzer, ohne dass er zum Verkauf steht. Was auf den Markt kommt, ist entsprechend knapper.</p>
<p><a class="cta" href="{BASE}">Immobilienpreise aller Zürcher Gemeinden</a><a class="cta sec" href="/#suche">Passende Gemeinden finden</a></p>
<h2>Vererbte Objekte pro Jahr, Schweiz</h2>
<div class="card tw"><table><thead><tr><th>Jahr</th><th>Vererbte Objekte</th><th>gegenüber Vorjahr</th></tr></thead><tbody>{rows}</tbody></table>
<p><small>Gebäude und Stockwerkeinheiten. {prov} provisorisch: Datenstand Ende April; einzelne Grundbuchämter hatten noch nicht alle Geschäfte erfasst, die Zahl kann noch steigen.</small></p></div>
<h2>Was gezählt wird</h2>
<ul>
<li>Grundlage sind die Daten aller kantonalen Grundbuchämter, als Zeitreihe ab {y0}.</li>
<li>Erbschaft umfasst Erbteilung, Vermächtnis und Erbvorbezug (z. B. Eltern übertragen das Haus zu Lebzeiten an die Kinder).</li>
<li>Gezählt werden nur bebaute Grundstücke; die Statistik enthält Anzahlen, keine Preise.</li>
</ul>
<h2>Quellen</h2>
<ul>
<li>Bundesamt für Statistik: <a href="{E(d['srcUrl'])}">Immobilien-Handänderungsstatistik {y1}</a>, Medienmitteilung vom 14.12.2026; Daten: <a href="{E(d['dataUrl'])}">Immobilien-Handänderungen nach Kanton, Objekttyp und Transaktionstyp, {y0}–{y1}</a>. Nutzung: {E(d.get('licence', ''))}.</li>
<li>Immobilienpreise der Zürcher Gemeinden: Statistisches Amt des Kantons Zürich, Handänderungsstatistik (<a href="{SRC_PRICES}">opendata.swiss</a>).</li>
</ul>"""
    org = {"@type": "Organization", "name": "apurion", "url": SITE + "/"}
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "apurion", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Kaufen oder erben?", "item": canon}]},
        {"@type": "Article", "headline": f"Kaufen oder erben? Jede vierte Immobilie in der Schweiz wird vererbt ({y1})",
         "description": desc, "url": canon, "inLanguage": "de", "datePublished": d["updated"], "dateModified": d["updated"],
         "author": org, "publisher": org, "isBasedOn": d["srcUrl"], "citation": d["dataUrl"],
         "about": [{"@type": "Thing", "name": "Immobilien-Handänderungen"}, {"@type": "Thing", "name": "Erbschaft"}],
         "spatialCoverage": {"@type": "Place", "name": "Schweiz"}}]}
    out = os.path.join(HERE, STATIM_PATH.strip("/"))
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "index.html"), "w").write(page(title, desc, canon, body, ld, d["updated"]))
    return canon, d["updated"]


def main():
    demo = json.load(open(os.path.join(HERE, "data", "demo.json")))
    zh = json.load(open(os.path.join(HERE, "data", "zh.json")))
    M, meta = demo["m"], demo["meta"]
    updated = meta.get("updated") or date.today().isoformat()
    tax_y = meta.get("taxYear")
    tt_date = (meta.get("transit") or {}).get("date", "")
    cent = {f["id"]: centroid(f["geometry"]) for f in zh["geo"]["features"]}
    slugs = {b: slug(m["n"]) for b, m in M.items()}
    assert len(set(slugs.values())) == len(slugs), "slug collision"
    org = {"@type": "Organization", "name": "apurion", "url": SITE + "/"}
    urls = []

    for b, m in M.items():
        n, s = m["n"], slugs[b]
        canon = f"{SITE}{BASE}zh/{s}/"
        ye, ve = last(m.get("etw")); yh, vh = last(m.get("efh"))
        years = sorted({y for k in ("etw", "efh") for y in (m.get(k) or {})}, key=int)
        lead = []
        if ve:
            lead.append(f"Im Jahr {ye} betrug der Median-Verkaufspreis einer Eigentumswohnung in {E(n)} <b>{chf(ve)}</b>.")
        if vh:
            lead.append(f"Ein Einfamilienhaus kostete im Median <b>{chf(vh)}</b>" + (f" ({yh})." if yh != ye else "."))
        if not lead:
            lead.append(f"Für {E(n)} veröffentlicht der Kanton in den letzten Jahren zu wenige Verkäufe für einen Median.")
        chg = ""
        if ve and m["etw"].get(str(int(ye) - 5)):
            p = 100 * (ve / m["etw"][str(int(ye) - 5)] - 1)
            chg = f" Der Wohnungs-Median liegt damit {abs(p):.0f} % {'über' if p >= 0 else 'unter'} dem Wert von {int(ye) - 5}."
        facts = []
        if m.get("tax") is not None:
            facts.append((f"Steuerfuss {tax_y} (ohne Kirche)", f"{m['tax']:.0f} %"))
        pt = m.get("pt") or {}
        if pt.get("min") is not None:
            facts.append(("ÖV nach Zürich HB", f"{pt['min']} Min."))
            if pt.get("ph"):
                facts.append(("Verbindungen pro Stunde (7–8 Uhr)", str(pt["ph"])))
        if m.get("car") is not None:
            facts.append(("Auto nach Zürich HB, ohne Verkehr", f"{m['car']} Min."))
        if ye:
            facts.insert(0, (f"Eigentumswohnung, Median {ye}", chf(ve)))
        if yh:
            facts.insert(1 if ye else 0, (f"Einfamilienhaus, Median {yh}", chf(vh)))
        rows = "".join(f"<tr><td>{y}</td><td>{num(m['etw'][y]) if (m.get('etw') or {}).get(y) else '–'}</td>"
                       f"<td>{num(m['efh'][y]) if (m.get('efh') or {}).get(y) else '–'}</td></tr>" for y in reversed(years))
        near = sorted((km(cent[b], cent[o]), o) for o in M if o != b and o in cent and b in cent)[:5]
        nrows = ""
        for _, o in near:
            oy, ov = last(M[o].get("etw"))
            nrows += (f"<tr><td><a href=\"{BASE}zh/{slugs[o]}/\">{E(M[o]['n'])}</a></td><td>{num(ov) + f' <small>({oy})</small>' if ov else '–'}</td>"
                      f"<td>{'%.0f %%' % M[o]['tax'] if M[o].get('tax') is not None else '–'}</td>"
                      f"<td>{str((M[o].get('pt') or {}).get('min', '–')) + ' Min.' if (M[o].get('pt') or {}).get('min') is not None else '–'}</td></tr>")
        title = f"Immobilienpreise {n}" + (f" {ye}" if ye else "") + ": Wohnungen und Häuser | apurion"
        desc = (f"Median-Verkaufspreis in {n}" + (f" {ye}: Eigentumswohnung {chf(ve)}" if ve else "") +
                (f", Einfamilienhaus {chf(vh)}" if vh else "") + ". Verlauf seit 2008, Steuerfuss und ÖV-Zeit nach Zürich HB – aus offiziellen Daten.")
        body = f"""<nav class="bc"><a href="/">apurion</a> › <a href="{BASE}">Immobilienpreise Kanton Zürich</a> › {E(n)}</nav>
<h1>Immobilienpreise {E(n)}</h1>
<p class="lead">{' '.join(lead)}{chg}</p>
<p class="mu">Median: Die Hälfte der verkauften Objekte war günstiger, die Hälfte teurer – jede Grösse, jedes Alter, jeder Zustand. Quelle: Handänderungsstatistik des Kantons Zürich.</p>
<div class="card"><dl>{''.join(f'<dt>{E(k)}</dt><dd>{E(v)}</dd>' for k, v in facts)}</dl></div>
<p><a class="cta" href="/#gemeinde/{b}">{E(n)} in der App ansehen</a><a class="cta sec" href="/#suche">Passende Gemeinden finden</a></p>
<h2>Verkaufspreise pro Jahr</h2>
<div class="card tw"><table><thead><tr><th>Jahr</th><th>Wohnung, CHF</th><th>Haus, CHF</th></tr></thead><tbody>{rows}</tbody></table>
<p><small>Median der Verkaufspreise. – = in diesem Jahr zu wenige Verkäufe, darum kein veröffentlichter Wert.</small></p></div>
<h2>Nachbargemeinden</h2>
<div class="card tw"><table><thead><tr><th>Gemeinde</th><th>Wohnung, CHF</th><th>Steuern</th><th>ÖV HB</th></tr></thead><tbody>{nrows}</tbody></table></div>
<h2>Quellen</h2>
<ul>
<li>Verkaufspreise: Statistisches Amt des Kantons Zürich, Handänderungsstatistik (<a href="{SRC_PRICES}">opendata.swiss</a>), Median pro Jahr, {years[0] if years else ''}–{years[-1] if years else ''}.</li>
<li>Steuerfuss {tax_y}: Statistisches Amt des Kantons Zürich, natürliche Personen ohne Kirchensteuer.</li>
<li>ÖV: Schweizer Fahrplan (transport.opendata.ch), schnellste Verbindung mit Abfahrt 7–8 Uhr an einem Dienstag{f', abgefragt für {tt_date}' if tt_date else ''}{f', ab Haltestelle {E(pt.get("stop"))}' if pt.get('stop') else ''}.</li>
<li>Auto: OpenStreetMap-Routing (FOSSGIS), ohne Verkehr, ab dem Zentrum der Gemeinde.</li>
</ul>"""
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "apurion", "item": SITE + "/"},
                {"@type": "ListItem", "position": 2, "name": "Immobilienpreise Kanton Zürich", "item": SITE + BASE},
                {"@type": "ListItem", "position": 3, "name": n, "item": canon}]},
            {"@type": "Dataset", "name": f"Immobilienpreise {n}: Median-Verkaufspreise von Eigentumswohnungen und Einfamilienhäusern",
             "description": f"Median-Verkaufspreise pro Jahr für Eigentumswohnungen und Einfamilienhäuser in {n} (Kanton Zürich), "
                            f"aus der Handänderungsstatistik des Kantons Zürich, dazu Steuerfuss und Reisezeiten nach Zürich HB.",
             "url": canon, "inLanguage": "de", "dateModified": updated, "creator": org, "isBasedOn": SRC_PRICES,
             "temporalCoverage": f"{years[0]}/{years[-1]}" if years else None,
             "spatialCoverage": {"@type": "Place", "name": f"{n}, Kanton Zürich, Schweiz"}}]}
        ld["@graph"][1] = {k: v for k, v in ld["@graph"][1].items() if v is not None}
        out = os.path.join(HERE, "de", "immobilienpreise", "zh", s)
        os.makedirs(out, exist_ok=True)
        open(os.path.join(out, "index.html"), "w").write(page(title, desc, canon, body, ld, updated))
        urls.append(canon)

    # list page
    rows = ""
    for b in sorted(M, key=lambda x: slugs[x]):
        m = M[b]; ye, ve = last(m.get("etw")); yh, vh = last(m.get("efh"))
        rows += (f"<tr><td><a href=\"{BASE}zh/{slugs[b]}/\">{E(m['n'])}</a></td><td>{num(ve) + f' <small>({ye})</small>' if ve else '–'}</td>"
                 f"<td>{num(vh) + f' <small>({yh})</small>' if vh else '–'}</td><td>{'%.0f %%' % m['tax'] if m.get('tax') is not None else '–'}</td></tr>")
    title = "Immobilienpreise im Kanton Zürich nach Gemeinde | apurion"
    desc = (f"Median-Verkaufspreise von Eigentumswohnungen und Einfamilienhäusern in allen {len(M)} Zürcher Gemeinden, "
            "mit Steuerfuss – aus der Handänderungsstatistik des Kantons Zürich.")
    body = f"""<nav class="bc"><a href="/">apurion</a> › Immobilienpreise Kanton Zürich</nav>
<h1>Immobilienpreise im Kanton Zürich nach Gemeinde</h1>
<p class="lead">Median-Verkaufspreise von Eigentumswohnungen und Einfamilienhäusern in {len(M)} Zürcher Gemeinden, jeweils im letzten Jahr mit genügend Verkäufen. Quelle: Handänderungsstatistik des Kantons Zürich (<a href="{SRC_PRICES}">opendata.swiss</a>).</p>
<p><a class="cta" href="/#suche">Passende Gemeinden finden</a></p>
<div class="card tw"><table><thead><tr><th>Gemeinde</th><th>Wohnung, CHF</th><th>Haus, CHF</th><th>Steuern {tax_y}</th></tr></thead><tbody>{rows}</tbody></table></div>"""
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": SITE + BASE, "inLanguage": "de",
          "dateModified": updated, "publisher": org}
    open(os.path.join(HERE, "de", "immobilienpreise", "index.html"), "w").write(page(title, desc, SITE + BASE, body, ld, updated))

    sm = [(SITE + "/", updated), (SITE + BASE, updated)]
    st = statim_page()
    if st:
        sm.append(st)
    sm += [(u, updated) for u in sorted(urls)]
    art = os.path.join(HERE, "de", "analysen", "articles.json")  # written by tools/build_insights.py
    if os.path.exists(art):
        sm.append((SITE + "/de/analysen/", updated))
        sm += [(a["url"], a["date"]) for a in json.load(open(art))]
    with open(os.path.join(HERE, "sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u, d in sm:
            f.write(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n")
        f.write("</urlset>\n")
    print(f"written: {len(urls)} municipality pages, list page, sitemap ({len(sm)} URLs)")


if __name__ == "__main__":
    main()
