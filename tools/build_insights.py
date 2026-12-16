#!/usr/bin/env python3
"""apurion Analysen: data-driven articles (Marketing & Communication, 15.12.2026).

Writes, from files already in the repo (no network):
  de/analysen/index.html                         overview of all articles
  de/analysen/<slug>/index.html                  one page per article

Articles are dated snapshots: run this script by hand when an article is written or
deliberately updated, not in the monthly data workflow, so published numbers do not
change silently. Every figure in an article is computed here from data/demo.json.
"""
import html, json, math, os, statistics as st

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://apurion.com"
BASE = "/de/analysen/"
E = html.escape

SERIF = '"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Charter,Georgia,serif'
CSS = """:root{--bg:#fff;--tx:#1d1d1f;--mu:#6e6e73;--li:#E3E3E8;--ac:#0066CC;--hero:#0B1F33;--herotx:#F5F5F7;--kick:#5AC8FA;--box:#F5F5F7;
--c1:#0066CC;--c2:#8E8E93;--beige:#F4F2EE}
@media (prefers-color-scheme:dark){:root{--bg:#000;--tx:#f5f5f7;--mu:#a1a1a6;--li:#2C2C2E;--ac:#2997FF;--hero:#0B1F33;--box:#1C1C1E;--c1:#2997FF;--c2:#8E8E93;--beige:#1C1C1E}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--tx);font:17px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
a{color:var(--ac)}
.hero{background:var(--hero);color:var(--herotx);padding:18px 20px 44px}
.top{max-width:720px;margin:0 auto;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid rgba(255,255,255,.18);padding-bottom:14px}
.top img{height:26px;display:block}.top a.sec{color:var(--herotx);text-decoration:none;font-size:.9rem;opacity:.85}
.hin{max-width:720px;margin:0 auto;text-align:center;padding-top:40px}
.kick{color:var(--kick);text-transform:uppercase;letter-spacing:.14em;font-size:.8rem;font-weight:600;margin:0 0 18px}
h1{font-family:SERIF;font-weight:500;font-size:clamp(2rem,8.5vw,3.2rem);line-height:1.12;letter-spacing:-.01em;margin:0 0 20px}
.dek{font-size:1.08rem;line-height:1.7;opacity:.9;margin:0 auto;max-width:600px}
.meta{font-size:.85rem;opacity:.7;margin-top:22px}
.heroviz{max-width:720px;margin:34px auto 0;background:rgba(255,255,255,.04);border-radius:14px;padding:14px 12px 8px}
main{max-width:680px;margin:0 auto;padding:28px 20px 48px}
h2{font-family:SERIF;font-weight:500;font-size:1.6rem;line-height:1.25;margin:40px 0 10px}
.tldr{background:var(--box);border-radius:16px;padding:18px 20px;margin:0 0 8px}.tldr h2{font-family:inherit;font-size:.8rem;text-transform:uppercase;letter-spacing:.12em;color:var(--mu);margin:0 0 8px;font-weight:600}
.tldr ul{margin:0;padding-left:20px}.tldr li{margin:6px 0}
figure{margin:26px 0}figcaption{font-size:.85rem;color:var(--mu);line-height:1.5;margin-top:6px}
figure .ft{font-weight:600;font-size:1rem;color:var(--tx);margin:0 0 6px}
svg text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
.big{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:22px 0}.big div{background:var(--box);border-radius:14px;padding:12px 14px}
.big b{display:block;font-family:SERIF;font-weight:500;font-size:1.7rem;line-height:1.15;font-variant-numeric:tabular-nums}.big span{font-size:.85rem;color:var(--mu)}
blockquote{font-family:SERIF;font-size:1.35rem;line-height:1.4;border-left:3px solid var(--ac);margin:28px 0;padding:2px 0 2px 18px}
ol.fn{font-size:.85rem;color:var(--mu);padding-left:20px}ol.fn li{margin:6px 0}
.cta{display:inline-block;background:var(--ac);color:#fff;text-decoration:none;font-weight:600;border-radius:980px;padding:11px 20px;margin:8px 8px 0 0}
.cards{list-style:none;padding:0;margin:0}.cards li{border-top:1px solid var(--li);padding:22px 0}.cards li:first-child{border-top:0}
.cards .k{color:var(--ac);text-transform:uppercase;letter-spacing:.12em;font-size:.75rem;font-weight:600}
.cards h2{margin:6px 0 6px;font-size:1.45rem}.cards h2 a{color:var(--tx);text-decoration:none}.cards p{margin:0;color:var(--mu)}
.tabs{display:flex;gap:22px;overflow-x:auto;border-bottom:1px solid var(--li);margin:0 0 8px;scrollbar-width:none}.tabs button{background:none;border:0;padding:12px 0;font:inherit;font-size:.95rem;color:var(--mu);border-bottom:3px solid transparent;white-space:nowrap;cursor:pointer}
.tabs button[aria-selected=true]{color:var(--tx);font-weight:600;border-bottom-color:var(--ac)}
.sect{font-family:SERIF;font-weight:500;font-size:clamp(2rem,8vw,2.6rem);line-height:1.1;margin:36px 0 10px}
.themes{display:grid;gap:14px;margin:18px 0 8px}.theme{background:var(--beige);padding:22px 22px 20px;border-radius:4px}
.theme i{display:flex;width:48px;height:48px;background:var(--hero);align-items:center;justify-content:center;margin-bottom:14px}
.theme h3{margin:0 0 6px;font-size:1.1rem}.theme p{margin:0;color:var(--mu);font-size:.95rem}
.listen{display:flex;gap:14px;align-items:center;background:var(--hero);color:var(--herotx);padding:18px 20px;border-radius:4px;margin:26px 0}.listen p{margin:0;font-size:.9rem;opacity:.8}.listen b{display:block;font-family:SERIF;font-weight:500;font-size:1.25rem}
.listen .pill{margin-left:auto;border:1.5px solid var(--kick);color:var(--kick);border-radius:980px;padding:7px 14px;font-size:.85rem;font-weight:600;white-space:nowrap}
footer{max-width:680px;margin:0 auto;padding:0 20px 40px;font-size:.85rem;color:var(--mu)}""".replace("SERIF", SERIF)

ORG = {"@type": "Organization", "name": "apurion", "url": SITE + "/"}


def chf(v):
    return "CHF " + f"{int(round(v, -3)):,}".replace(",", "’")


def mio(v):
    return f"{v / 1e6:.2f}" + " Mio."


def pct(v, d=1):
    return f"{v:.{d}f}" + " %"


def page(title, desc, canon, hero, body, ld, kicker_meta=""):
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canon}">
<meta name="theme-color" content="#0B1F33">
<meta property="og:type" content="article"><meta property="og:site_name" content="apurion"><meta property="og:locale" content="de_CH">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE}/icons/icon-512.png">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}</style>
<script data-goatcounter="https://apurion.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
</head>
<body>
<header class="hero">
<div class="top"><a href="/" aria-label="apurion Startseite"><img src="/img/logo/apurion-dark.svg" alt="apurion" width="120" height="26"></a><a class="sec" href="{BASE}">Analysen</a></div>
{hero}
</header>
<main>
{body}
</main>
<footer>© 2026 apurion · <a href="{BASE}">Alle Analysen</a> · <a href="/de/immobilienpreise/">Alle Zürcher Gemeinden</a> · <a href="/">Startseite</a> · <a href="mailto:info@apurion.com">info@apurion.com</a><br>Keine Finanzberatung. Zahlen ohne Gewähr; massgebend sind die genannten Quellen. Besuche werden anonym und ohne Cookies gezählt (GoatCounter).</footer>
</body>
</html>
"""


# ---------- article 1: price gap between cheap and expensive municipalities ----------

def trend(series, y0, y1):
    """Annual growth of a log-linear trend line through the medians y0..y1 (needs ≥ 2/3 of the years)."""
    p = [(int(y), math.log(v)) for y, v in series.items() if v and y0 <= int(y) <= y1]
    if len(p) < (y1 - y0 + 1) * 2 / 3:
        return None
    mx = st.mean(a for a, _ in p); my = st.mean(b for _, b in p)
    b = sum((a - mx) * (c - my) for a, c in p) / sum((a - mx) ** 2 for a, _ in p)
    return 100 * (math.exp(b) - 1)


def corr(xs, ys):
    mx, my = st.mean(xs), st.mean(ys)
    return sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys))


def gap_data(demo):
    rows = []
    for bfs, m in demo["m"].items():
        e = m.get("etw") or {}
        b0 = [e[y] for y in ("2008", "2009", "2010") if e.get(y)]
        b1 = [e[y] for y in ("2023", "2024", "2025") if e.get(y)]
        if len(b0) < 2 or len(b1) < 2:
            continue
        g08, g13 = trend(e, 2008, 2025), trend(e, 2013, 2025)
        if g08 is None or g13 is None:
            continue
        rows.append({"bfs": bfs, "n": m["n"], "e": e, "b0": st.mean(b0), "b1": st.mean(b1), "g08": g08, "g13": g13,
                     "pt": (m.get("pt") or {}).get("min")})
    rows.sort(key=lambda r: r["b0"])
    q = len(rows) // 4
    Q = [rows[:q], rows[q:2 * q], rows[2 * q:3 * q], rows[3 * q:]]
    years = list(range(2008, 2026))
    line = lambda grp: [st.median([r["e"][str(y)] for r in grp if r["e"].get(str(y))]) for y in years]
    pts = [r for r in rows if r["pt"]]
    return {
        "n": len(rows), "Q": Q, "years": years, "lo": line(Q[0]), "hi": line(Q[3]),
        "q": [{"n": len(g), "b0": st.median(r["b0"] for r in g), "b1": st.median(r["b1"] for r in g),
               "g08": st.median(r["g08"] for r in g), "g13": st.median(r["g13"] for r in g)} for g in Q],
        "r08": corr([math.log(r["b0"]) for r in rows], [r["g08"] for r in rows]),
        "r13": corr([math.log(r["b0"]) for r in rows], [r["g13"] for r in rows]),
        "rpt": corr([r["pt"] for r in pts], [r["g13"] for r in pts]), "npt": len(pts), "pts": pts,
    }


def svg_lines(d, w=380, h=250, hero=False):
    """Median price of the cheapest and the most expensive quarter, log scale."""
    ys, lo, hi = d["years"], d["lo"], d["hi"]
    L, R, T, B = 58, 82, 14, 26
    vmin, vmax = 380_000, 2_600_000
    X = lambda y: L + (y - ys[0]) / (ys[-1] - ys[0]) * (w - L - R)
    Y = lambda v: T + (math.log(vmax) - math.log(v)) / (math.log(vmax) - math.log(vmin)) * (h - T - B)
    tx = "rgba(245,245,247,.75)" if hero else "var(--mu)"
    grid = "rgba(255,255,255,.12)" if hero else "var(--li)"
    c1 = "#5AC8FA" if hero else "var(--c1)"
    c2 = "#F5F5F7" if hero else "var(--c2)"
    o = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Median-Verkaufspreis von Wohnungen: teuerstes und günstigstes Viertel der Zürcher Gemeinden, 2008 bis 2025">']
    for v in (500_000, 1_000_000, 2_000_000):
        o.append(f'<line x1="{L}" x2="{w - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{grid}"/>')
        lab = f"{v / 1e6:g}" + " Mio."
        o.append(f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="12" fill="{tx}">{lab}</text>')
    for y in (2008, 2013, 2019, 2025):
        o.append(f'<text x="{X(y):.1f}" y="{h - 8}" text-anchor="middle" font-size="12" fill="{tx}">{y}</text>')
    # Text colours are kept apart from line colours: grey --c2 (#8E8E93) is fine for a line but only 3.26:1 as text on white,
    # so its label uses --mu (5.07:1 light, 8.16:1 dark). Blue --c1 passes as text (5.57:1 light, 6.96:1 dark).
    t2 = c2 if hero else "var(--mu)"
    for vals, col, tcol, lab in ((hi, c2, t2, "Teuerstes Viertel"), (lo, c1, c1, "Günstigstes Viertel")):
        pts = " ".join(f"{X(y):.1f},{Y(v):.1f}" for y, v in zip(ys, vals))
        o.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.6" stroke-linejoin="round"/>')
        o.append(f'<circle cx="{X(ys[-1]):.1f}" cy="{Y(vals[-1]):.1f}" r="3.5" fill="{col}"/>')
        o.append(f'<text x="{X(ys[-1]) + 8:.1f}" y="{Y(vals[-1]) - 4:.1f}" font-size="12" font-weight="600" fill="{tcol}">{lab.split()[0]}</text>')
        o.append(f'<text x="{X(ys[-1]) + 8:.1f}" y="{Y(vals[-1]) + 11:.1f}" font-size="12" fill="{tx}">{mio(vals[-1])}</text>')
    o.append("</svg>")
    return "".join(o)


def svg_scatter(d, w=380, h=260):
    pts = d["pts"]
    L, R, T, B = 40, 14, 14, 40
    xmax = 60
    gmin, gmax = 1.0, 6.0
    X = lambda v: L + min(v, xmax) / xmax * (w - L - R)
    Y = lambda g: T + (gmax - max(gmin, min(gmax, g))) / (gmax - gmin) * (h - T - B)
    o = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Preisanstieg pro Jahr seit 2013 gegen ÖV-Reisezeit nach Zürich HB, je Gemeinde">']
    for g in (2, 3, 4, 5):
        o.append(f'<line x1="{L}" x2="{w - R}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="var(--li)"/><text x="{L - 6}" y="{Y(g) + 4:.1f}" text-anchor="end" font-size="12" fill="var(--mu)">{g} %</text>')
    for m in (0, 20, 40, 60):
        o.append(f'<text x="{X(m):.1f}" y="{h - 20}" text-anchor="middle" font-size="12" fill="var(--mu)">{m}</text>')
    o.append(f'<text x="{(L + w - R) / 2:.1f}" y="{h - 4}" text-anchor="middle" font-size="12" fill="var(--mu)">Minuten mit dem ÖV bis Zürich HB</text>')
    for r in pts:
        o.append(f'<circle cx="{X(r["pt"]):.1f}" cy="{Y(r["g13"]):.1f}" r="4" fill="var(--c1)" fill-opacity=".55"><title>{E(r["n"])}: {pct(r["g13"])} pro Jahr, {r["pt"]} Min.</title></circle>')
    o.append("</svg>")
    return "".join(o)


def article_gap(demo):
    d = gap_data(demo)
    q0, q3 = d["q"][0], d["q"][3]
    gap0, gap1 = q3["b0"] - q0["b0"], q3["b1"] - q0["b1"]
    ratio0, ratio1 = q3["b0"] / q0["b0"], q3["b1"] / q0["b1"]
    slug = "preisabstand-zuercher-gemeinden"
    canon = SITE + BASE + slug + "/"
    title = "Gleichschritt statt Aufholjagd: Günstige Zürcher Gemeinden holen nicht auf"
    desc = (f"Seit 2013 steigen die Wohnungspreise in günstigen und teuren Zürcher Gemeinden fast gleich schnell, "
            f"rund {pct(q0['g13'])} und {pct(q3['g13'])} pro Jahr. In Franken ist der Abstand darum von {chf(gap0)} auf {chf(gap1)} gewachsen. "
            f"Analyse von {d['n']} Gemeinden mit amtlichen Verkaufspreisen.")
    published = "2026-12-15"
    dates = "15. Dezember 2026"
    hero = f"""<div class="hin">
<p class="kick">Analyse · Wohneigentum Kanton Zürich</p>
<h1>Gleichschritt statt Aufholjagd</h1>
<p class="dek">Günstige Gemeinden werden oft als Geheimtipp mit Aufholpotenzial gehandelt. Die amtlichen Verkaufspreise aus {d['n']} Zürcher Gemeinden zeigen etwas anderes: Seit 2013 wachsen günstig und teuer im gleichen Tempo, und der Abstand in Franken wird grösser.</p>
<p class="meta">apurion Analysen · {dates} · 4 Min. Lesezeit</p>
</div>
<div class="heroviz">{svg_lines(d, hero=True)}</div>"""
    q_rows = "".join(
        f"<li><b>{['Günstigstes', 'Zweites', 'Drittes', 'Teuerstes'][i]} Viertel</b>: {chf(q['b0'])} → {chf(q['b1'])}, seit 2013 {pct(q['g13'])} pro Jahr</li>"
        for i, q in enumerate(d["q"]))
    cheap = ", ".join(r["n"] for r in d["Q"][0][:6])
    dear = ", ".join(r["n"] for r in d["Q"][3][-6:])
    body = f"""<section class="tldr"><h2>Das Wichtigste in Kürze</h2><ul>
<li>Seit 2013 steigen Wohnungspreise im günstigsten und im teuersten Viertel der Zürcher Gemeinden fast gleich schnell: {pct(q0['g13'])} und {pct(q3['g13'])} pro Jahr.</li>
<li>Darum bleibt das Verhältnis gleich: Teure Gemeinden kosten {f'{ratio1:.1f}'}-mal so viel wie günstige, wie schon 2008–2010 ({f'{ratio0:.1f}'}-mal).</li>
<li>In Franken wächst der Abstand: von {chf(gap0)} auf {chf(gap1)} für eine typische Wohnung.</li>
<li>Die Reisezeit nach Zürich HB erklärt kaum, wie stark die Preise seit 2013 gestiegen sind.</li>
</ul></section>

<h2>Die These vom Aufholen</h2>
<p>Wer im Kanton Zürich eine Wohnung sucht, hört oft denselben Rat: Kauf dort, wo es noch günstig ist, die Preise holen auf. Der Gedanke klingt plausibel. Wenn die teuren Lagen am See und in der Stadt ausgereizt sind, müsste die Nachfrage in die günstigeren Gemeinden ausweichen und dort die Preise schneller treiben.</p>
<p>Wir haben das mit den amtlichen Verkaufspreisen geprüft. Grundlage sind die Mediane der tatsächlich bezahlten Preise für Wohnungen aus der Handänderungsstatistik des Kantons Zürich¹. Ausgewertet sind {d['n']} Gemeinden, für die es genug Verkäufe gibt, um einen Trend über die Jahre zu rechnen. Wir haben sie nach ihrem Preisniveau 2008–2010 in vier gleich grosse Gruppen geteilt.</p>

<figure><p class="ft">Zwei Linien, gleiche Steigung</p>{svg_lines(d)}
<figcaption>Median der Verkaufspreise für Wohnungen im günstigsten und im teuersten Viertel der Gemeinden ({q0['n']} bzw. {q3['n']} Gemeinden), logarithmische Skala: Gleiche Steigung heisst gleiches Wachstum in Prozent. Quelle: Statistisches Amt des Kantons Zürich, Handänderungsstatistik; Auswertung apurion.</figcaption></figure>

<h2>Was die Zahlen zeigen</h2>
<p>Auf den ersten Blick scheint die These zu stimmen. Rechnet man ab 2008, sind die günstigen Gemeinden mit rund {pct(q0['g08'])} pro Jahr schneller gewachsen als die teuren mit {pct(q3['g08'])}. Dieser Vorsprung entstand aber in den Jahren 2008 bis 2012; danach verschwindet er. Ein Teil davon ist vermutlich ein statistischer Effekt: In kleinen Gemeinden mit wenigen Verkäufen schwankt der Median stark, und ein zufällig tiefer Startwert erzeugt später ein scheinbar hohes Wachstum².</p>
<p>Ab 2013 ist das Bild klar. Alle vier Gruppen wachsen fast gleich schnell:</p>
<ul>{q_rows}</ul>

<div class="big"><div><b>{f'{ratio0:.2f}'}×</b><span>teuer gegenüber günstig, 2008–2010</span></div><div><b>{f'{ratio1:.2f}'}×</b><span>teuer gegenüber günstig, 2023–2025</span></div>
<div><b>{chf(gap0)}</b><span>Abstand in Franken, 2008–2010</span></div><div><b>{chf(gap1)}</b><span>Abstand in Franken, 2023–2025</span></div></div>

<blockquote>Prozentual bleibt der Abstand gleich, in Franken hat er sich fast verdoppelt.</blockquote>

<p>Für Käuferinnen und Käufer heisst das: Der Einstieg in eine teurere Gemeinde ist heute nicht nur gleich schwer wie vor 15 Jahren, sondern braucht deutlich mehr Eigenkapital. Wer 20 Prozent Eigenmittel einbringt, braucht für eine typische Wohnung im teuersten Viertel heute rund {chf(0.2 * q3['b1'])}, im günstigsten rund {chf(0.2 * q0['b1'])}.</p>
<p>Zum günstigsten Viertel gehören etwa {E(cheap)}. Zum teuersten etwa {E(dear)}.</p>

<h2>Auch die Nähe zu Zürich erklärt das Wachstum nicht</h2>
<p>Eine zweite verbreitete Annahme: Gemeinden mit kurzer Fahrt nach Zürich würden stärker zulegen. Die Daten zeigen dafür nur einen schwachen Hinweis. Gemeinden mit kürzerer ÖV-Fahrt nach Zürich HB sind seit 2013 im Schnitt leicht stärker gewachsen, der Zusammenhang ist aber schwach und statistisch nicht gesichert (Korrelation {f'{d["rpt"]:.2f}'} über {d['npt']} Gemeinden)³. Die Reisezeit bestimmt vor allem, wie teuer eine Gemeinde ist, kaum, wie schnell sie teurer wird.</p>

<figure><p class="ft">Reisezeit und Preisanstieg: kaum ein Muster</p>{svg_scatter(d)}
<figcaption>Jeder Punkt ist eine Gemeinde. Senkrecht: Preisanstieg für Wohnungen pro Jahr, Trendlinie 2013–2025. Waagrecht: schnellste ÖV-Verbindung nach Zürich HB, Abfahrt 07–08 Uhr an einem Dienstag. Quellen: Statistisches Amt des Kantons Zürich; transport.opendata.ch; Auswertung apurion.</figcaption></figure>

<h2>Was das für die Wahl der Gemeinde heisst</h2>
<p>Seit 2013 zeigen die Daten keinen Aufholeffekt: Günstige und teure Gemeinden wuchsen gleich schnell. Ein Preisvorteil blieb in Prozent erhalten und wurde in Franken grösser. Für die Wahl einer Gemeinde zählen darum vor allem Lage, Arbeitsweg, Steuern und Budget; ein künftiger Aufholeffekt lässt sich aus diesen Zahlen nicht ableiten.</p>
<p>Wie es weitergeht, sagen diese Zahlen nicht. Sie beschreiben die Vergangenheit, und Zinsen, Bautätigkeit und Zuwanderung können das Muster ändern.</p>
<p><a class="cta" href="/#finden">Passende Gemeinde finden</a><a class="cta" style="background:none;color:var(--ac);border:1.5px solid var(--ac)" href="/de/immobilienpreise/">Alle Gemeinden</a></p>

<h2 style="font-size:1.1rem">Methode und Quellen</h2>
<ol class="fn">
<li>Statistisches Amt des Kantons Zürich, Handänderungsstatistik: Median der Verkaufspreise von Wohnungen im Stockwerkeigentum pro Gemeinde und Jahr, nur Jahre mit genügend Verkäufen (opendata.swiss). Datenstand {E(demo['meta']['updated'])}. Preise nominal, nicht teuerungsbereinigt. Einbezogen sind Gemeinden mit mindestens zwei Jahreswerten 2008–2010 und 2023–2025 und mit Werten in mindestens zwei Dritteln der Jahre 2008–2025 und 2013–2025 ({d['n']} von 160).</li>
<li>Wachstum = Steigung einer log-linearen Trendlinie durch die Jahresmediane, gleich wie auf apurion.com. Gruppen nach dem Mittel 2008–2010; Gruppenwerte sind Mediane der Gemeinden. Korrelation zwischen Preisniveau 2008–2010 (log) und Wachstum: {f'{d["r08"]:.2f}'} für 2008–2025, {f'{d["r13"]:.2f}'} für 2013–2025. Ein Median bildet auch ab, welche Wohnungen verkauft wurden (Grösse, Alter, Neubau), nicht nur die Preisentwicklung gleicher Wohnungen.</li>
<li>ÖV: schnellste Verbindung ab der Gemeinde nach Zürich HB, Abfahrt 07:00–08:00 an einem Dienstag (transport.opendata.ch, Fahrplan {E(demo['meta']['transit']['date'])}). Pearson-Korrelation mit dem Wachstum 2013–2025, ohne Gemeinden ohne Reisezeit; bei {d['npt']} Gemeinden ist ein Wert dieser Grösse statistisch nicht signifikant (p > 0.1).</li>
</ol>
<p class="mu" style="font-size:.85rem;color:var(--mu)">Diese Analyse beschreibt vergangene Preise und ist keine Prognose. Sie ist keine Anlage-, Hypothekar- oder Steuerberatung.</p>"""
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "apurion", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Analysen", "item": SITE + BASE},
            {"@type": "ListItem", "position": 3, "name": "Gleichschritt statt Aufholjagd", "item": canon}]},
        {"@type": "Article", "headline": title, "description": desc, "url": canon, "inLanguage": "de",
         "datePublished": published, "dateModified": published, "author": ORG, "publisher": ORG,
         "isBasedOn": "https://opendata.swiss/de/dataset/immobilienpreise-im-kanton-zurich",
         "spatialCoverage": {"@type": "Place", "name": "Kanton Zürich"}}]}
    out = os.path.join(HERE, "de", "analysen", slug)
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "index.html"), "w").write(page(title + " | apurion", desc, canon, hero, body, ld))
    return {"slug": slug, "url": canon, "date": published, "dates": dates, "kicker": "Analyse", "topic": "preise",
            "title": "Gleichschritt statt Aufholjagd",
            "teaser": f"Günstige Zürcher Gemeinden holen nicht auf: Seit 2013 wachsen günstig und teuer gleich schnell, und der Abstand in Franken ist auf {chf(gap1)} gewachsen."}


EXTRA = [  # existing static analysis pages, listed in the overview too
    {"url": SITE + "/de/kaufen-oder-erben-2025/", "date": "2026-12-14", "dates": "14. Dezember 2026", "kicker": "Kurzanalyse", "topic": "preise",
     "title": "Kaufen oder erben?",
     "teaser": "Jede vierte Immobilie in der Schweiz wechselt durch Erbschaft den Besitzer, im Kanton Zürich fast jede dritte. Die neue BFS-Statistik im Überblick."},
]


ICON = {  # simple line icons on the navy square
    "preise": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M3 17l5-5 4 3 8-8"/><path d="M15 7h5v5"/></svg>',
    "tragbarkeit": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/></svg>',
    "prognose": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M3 20h18"/><path d="M4 16l5-4 4 2 7-7"/><path d="M14 7h6v6" stroke-dasharray="2 2"/></svg>',
}
THEMES = [
    ("preise", "Preise und Mieten", "Wie sich Wohnungs- und Hauspreise und Mieten in den Gemeinden entwickeln, gerechnet mit amtlichen Verkaufspreisen."),
    ("tragbarkeit", "Tragbarkeit", "Wer sich wo ein Eigenheim leisten kann: Einkommen, Eigenmittel, Zinsen und Steuern im Vergleich."),
    ("prognose", "Ausblick", "Szenarien bis 2031 mit offengelegter Methode und einem ehrlichen Blick darauf, wie gut solche Modelle früher lagen."),
]


def overview(items):
    canon = SITE + BASE
    title = "Analysen zum Wohneigentum in der Schweiz | apurion"
    desc = "Datengestützte Analysen von apurion zu Wohnungs- und Hauspreisen, Mieten und Tragbarkeit, auf Basis amtlicher Statistiken."
    hero = """<div class="hin">
<p class="kick">apurion Analysen</p>
<h1>Was die amtlichen Zahlen über Wohneigentum verraten</h1>
<p class="dek">Ruhig, nachvollziehbar und mit offengelegter Methode: Analysen zu Preisen, Mieten und Tragbarkeit in der Schweiz, gerechnet mit amtlichen Daten.</p>
</div>"""
    tabs = '<div class="tabs" role="tablist"><button role="tab" aria-selected="true" data-t="">Alle</button>' + "".join(
        f'<button role="tab" aria-selected="false" data-t="{k}">{E(n)}</button>' for k, n, _ in THEMES) + "</div>"
    li = "".join(f"""<li data-t="{i['topic']}"><span class="k">{E(i['kicker'])} · {E(i['dates'])}</span><h2><a href="{i['url'].replace(SITE, '')}">{E(i['title'])}</a></h2><p>{E(i['teaser'])}</p></li>"""
                 for i in sorted(items, key=lambda i: i["date"], reverse=True))
    themes = "".join(f'<div class="theme"><i aria-hidden="true">{ICON[k]}</i><h3>{E(n)}</h3><p>{E(t)}</p></div>' for k, n, t in THEMES)
    body = f"""<h2 class="sect" style="margin-top:0">Neueste Analysen</h2>
{tabs}
<ul class="cards" id="list">{li}</ul>
<div class="listen"><div><b>apurion Podcast</b><p>Jede Analyse in zehn Minuten zum Anhören, gesprochen von einer KI-Stimme.</p></div><span class="pill">Bald</span></div>
<h2 class="sect">Themen</h2>
<p>Worüber wir schreiben, und mit welchen Daten.</p>
<div class="themes">{themes}</div>
<script>document.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>{{document.querySelectorAll('.tabs button').forEach(x=>x.setAttribute('aria-selected',x===b));
document.querySelectorAll('#list li').forEach(l=>l.hidden=!!b.dataset.t&&l.dataset.t!==b.dataset.t)}})</script>"""
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": canon, "inLanguage": "de", "publisher": ORG}
    os.makedirs(os.path.join(HERE, "de", "analysen"), exist_ok=True)
    open(os.path.join(HERE, "de", "analysen", "index.html"), "w").write(page(title, desc, canon, hero, body, ld))


def main():
    demo = json.load(open(os.path.join(HERE, "data", "demo.json")))
    items = [article_gap(demo)] + EXTRA
    overview(items)
    json.dump([{k: i[k] for k in ("url", "date")} for i in items if i["url"].startswith(SITE + BASE)],
              open(os.path.join(HERE, "de", "analysen", "articles.json"), "w"), indent=1)
    print("written:", BASE, len(items), "items")


if __name__ == "__main__":
    main()
