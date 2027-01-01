"""Steuerfüsse Aargau: amtliche Verzeichnisse (ag.ch, PDF) lesen und als JSON ausgeben. Schreibt nichts ins Repo. Aufruf: Workflow «probe»."""
import io, json, re, subprocess, sys, urllib.request
from urllib.parse import urljoin
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pdfplumber==0.11.4"], check=True)
import pdfplumber

START = ["https://www.ag.ch/de/themen/steuern-finanzen/steuern/steuern-berechnen/steuerberechnungen-neu"]
BASE = "https://www.ag.ch/media/kanton-aargau/dfr/dokumente/steuern/natuerliche-personen/steuerberechnung-tarife-natuerliche-personen/"
EXTRA = [BASE + x for x in ("2017-steuerfuesse-2.pdf", "2019-steuerfuesse-ag6.pdf", "2021-steuerfuesse5-ag.pdf", "gemeinde-und-kirchensteuerf-sse-2022.pdf",
                            "gemeinde-und-kirchensteuerf-sse-2023.pdf", "gemeinde-und-kirchensteuerf-sse-2025-v6.pdf", "gemeinde-und-kirchensteuerf-sse-2026-v5.pdf")]


def get(u):
    r = urllib.request.Request(u, headers={"User-Agent": "steuerfuss-probe/1.0"})
    with urllib.request.urlopen(r, timeout=60) as f:
        return f.read()


urls = []
for s in START:
    try:
        h = get(s).decode("utf-8", "replace")
        for m in re.findall(r'href="([^"]+?\.pdf[^"]*)"', h):
            u = urljoin(s, m.replace("&amp;", "&"))
            if re.search(r"steuerf", u, re.I) and u not in urls:
                urls.append(u)
    except Exception as e:
        print("SEITE", s, type(e).__name__, e)
for u in EXTRA:
    if u not in [x.split("?")[0] for x in urls]:
        urls.append(u)
for u in urls:
    if not u.startswith("https://www.ag.ch/"):
        print("FREMD", u[:150])
        continue
    try:
        with pdfplumber.open(io.BytesIO(get(u))) as pdf:
            text = "\n".join(p.extract_text() or "" for p in pdf.pages)
    except Exception as e:
        print("FEHLER", u, type(e).__name__, e)
        continue
    y = re.search(r"für das Jahr\s*(\d{4})", text)
    st = re.search(r"Stand[^)\n]*|\d{1,2}\. \w+ \d{4}", text)
    rows = {}
    for line in text.split("\n"):
        m = re.match(r"^([A-ZÄÖÜ][A-Za-zÀ-ÿ.\-' ]*?(?: ?\([A-Za-z]+\))?)\s*(?:\d\)|\*)*\s+(\d{2,3})(?:\s|$)", line.strip())
        if m and 20 <= int(m[2]) <= 150:
            rows.setdefault(m[1].strip(), []).append(int(m[2]))
    print("QUELLE", json.dumps({"u": u, "jahr": y and y[1], "stand": st and st[0], "n": len(rows)}, ensure_ascii=False))
    print("DATEN", json.dumps({"jahr": y and y[1], "r": rows}, ensure_ascii=False))
    print("ROH", json.dumps(text.split("\n")[:25] + text.split("\n")[-12:], ensure_ascii=False))
