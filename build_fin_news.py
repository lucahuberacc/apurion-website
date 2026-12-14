"""Finance news for the start page's Top News: headlines of the Swiss National Bank's general press releases
(official RSS, https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds).

Only headline, date and link are kept (no text), and only releases relevant to home buyers: monetary policy
assessments, policy rate, financial stability, mortgages and real estate. robots.txt is checked before each fetch.
Use permitted by the SNB for non-commercial purposes (decision Luca, 11.12.2026: fine while apurion is non-commercial).

Writes data/fin_news.json {updated, src, srcUrl, items: {de|en|fr: [{d, t, u, s}]}} with the last 60 days.
Keeps the previous file for a language whose feed fails."""
import datetime as dt, json, os, re, urllib.request, urllib.robotparser, xml.etree.ElementTree as ET

UA = "apurion-data-bot/1.0 (+https://apurion.com)"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "fin_news.json")
FEEDS = {l: f"https://www.snb.ch/public/rss/{l}/pressrel" for l in ("de", "en", "fr")}
KEEP = re.compile(r"lagebeurteilung|leitzins|geldpolitik|finanzstabilit|hypothek|immobil|wohn|"
                  r"monetary policy|policy rate|financial stability|mortgage|real estate|residential|"
                  r"politique monétaire|situation économique et monétaire|taux directeur|stabilité financière|hypothéc|immobili|logement", re.I)
DAYS = 60
# Von Hand gesetzte Top-Storys anderer amtlicher Quellen (Luca, 14.12.2026: BFS-Handänderungsstatistik über der SNB).
# Sie bleiben, solange sie jünger als DAYS sind; die Startseite zeigt ohnehin nur die letzten 14 Tage.
PINNED = {
    "de": [{"d": "2026-12-14", "t": "Kaufen oder erben? Im Kanton Zürich wird fast jede dritte Immobilie vererbt",
            "u": "https://apurion.com/de/kaufen-oder-erben-2025/", "s": "BFS"}],
    "en": [{"d": "2026-12-14", "t": "Buy or inherit? In Zurich, almost one in three properties is inherited",
            "u": "https://apurion.com/de/kaufen-oder-erben-2025/", "s": "BFS"}],
    "fr": [{"d": "2026-12-14", "t": "Acheter ou hériter ? À Zurich, près d'un bien immobilier sur trois est hérité",
            "u": "https://apurion.com/de/kaufen-oder-erben-2025/", "s": "OFS"}],
}
NS ={"dc": "http://purl.org/dc/elements/1.1/", "atom": "http://www.w3.org/2005/Atom"}


def allowed(url):
    rp = urllib.robotparser.RobotFileParser("https://www.snb.ch/robots.txt")
    try:
        rp.read()
    except Exception as e:  # robots.txt not reachable: be careful and skip
        print("robots.txt not readable", e)
        return False
    return rp.can_fetch(UA, url)


def parse_date(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        pass
    try:
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(s).date()
    except Exception:
        return None


def parse(xml_bytes):
    root = ET.fromstring(xml_bytes)
    out = []
    for it in root.iter("item"):
        t = (it.findtext("title") or "").strip()
        u = (it.findtext("link") or "").strip()
        d = parse_date(it.findtext("dc:date", namespaces=NS) or it.findtext("pubDate"))
        if t and u.startswith("https://") and d:
            t = re.sub(r"^\d{4}-\d{2}-\d{2}\s*[-–]\s*", "", re.sub(r"\s+", " ", t))  # the feed puts the date in front of the title
            out.append({"d": d.isoformat(), "t": t[:200], "u": u, "s": "SNB"})
    return out


def main(today=None):
    today = today or dt.date.today()
    try:
        old = json.load(open(OUT, encoding="utf-8")).get("items", {})
    except Exception:
        old = {}
    items = {}
    for lang, url in FEEDS.items():
        try:
            if not allowed(url):
                raise RuntimeError("not allowed by robots.txt")
            raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read()
            rows = [r for r in parse(raw) if KEEP.search(r["t"]) and (today - dt.date.fromisoformat(r["d"])).days <= DAYS]
            items[lang] = sorted(rows, key=lambda r: r["d"], reverse=True)[:10]
            print(lang, len(items[lang]), "relevant", [r["d"] + " " + r["t"][:60] for r in items[lang][:3]])
        except Exception as e:
            print("feed failed", lang, e)
            items[lang] = [r for r in old.get(lang, []) if r.get("s") == "SNB"]
    for lang, pins in PINNED.items():
        keep = [p for p in pins if (today - dt.date.fromisoformat(p["d"])).days <= DAYS]
        urls = {p["u"] for p in keep}
        items[lang] = sorted(keep + [r for r in items.get(lang, []) if r["u"] not in urls], key=lambda r: r["d"], reverse=True)
    json.dump({"updated": today.isoformat(), "src": "Schweizerische Nationalbank, Medienmitteilungen (RSS)",
               "srcUrl": "https://www.snb.ch/en/services-events/digital-services/rss-calendar-feeds", "items": items},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
