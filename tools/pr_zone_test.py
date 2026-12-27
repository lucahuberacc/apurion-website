#!/usr/bin/env python3
"""Selbsttest für tools/pr_zone.py (ohne Netz)."""
import sys
from pr_zone import cache_ok, zone

P = '<h1>Titel</h1><style>.a{color:#777;padding:4px}.b{display:none}</style><script>const s="<style>";let zins=1;color:1</script><style>.c{gap:1px}</style>'
SW = lambda n: f'const CACHE = "apurion-v{n}";\nconst LIVE = /x/;'
ok = lambda *c, n=9: not zone(list(c), n)
page = lambda a, b, f="index.html": ("M", f, "100644", P, P.replace(a, b))
add = lambda f, mode="100644": ("A", f, mode, "", "")
mod = lambda f: ("M", f, "100644", "a", "b")

GREEN = {
    "Abstand mit Cache-Erhöhung": ok(page("4px", "6px 12px"), ("M", "sw.js", "100644", SW(158), SW(159))),
    "neuer Browser-Test": ok(add("uat/neu_check.js")),
    "neuer Python-Test": ok(add("tools/neu_test.py")),
}
RED = {
    "Text der Startseite": ok(page("Titel", "Neu")),
    "Berechnung in der Seite": ok(page("zins=1", "zins=2")),
    "Skript, das wie CSS aussieht": ok(page("color:1", "color:2")),
    "Element ausblenden": ok(page("padding:4px", "display:none")),
    "Selektor ändern": ok(page(".b{", ".a{")),
    "Text unsichtbar machen": ok(page("#777", "transparent")),
    "fremde Adresse im CSS": ok(page("#777", "url(//x.org)")),
    # Befunde von Apurion, 27.12.2026 05:24
    **{f"CSS-Wert {v}": ok(page("4px", v)) for v in ("-999px", "9999px", "100vw", "calc(1px*9999)", "")},
    **{f"Farbe {v}": ok(page("#777", v)) for v in ("rgba(0,0,0,0)", "#0000", "#fff")},
    "sw.js mehr als die Version": ok(("M", "sw.js", "100644", SW(158), SW(159).replace("/x/", "/y/"))),
    "Cache-Version zurück": ok(("M", "sw.js", "100644", SW(158), SW(157))),
    "Verknüpfung statt Datei": ok(add("uat/neu_check.js", "120000")),
    "gelöschter Test": ok(("D", "uat/uat.js", "000000", "", "")),
    "zu gross": ok(add("uat/neu_check.js"), n=201),
    "grün und rot gemischt": ok(add("uat/neu_check.js"), mod("commute_all.py")),
    "leerer PR": ok(),
    **{f"{f} ändern": ok(mod(f)) for f in (
        "data/demo.json", "demo-i18n.js", "build_rents.py", "value_model.py", "uat/uat.js", "tools/check_data.py",
        "tools/pr_zone.py", "AGENTS.md", ".github/workflows/uat.yaml", "LICENSE", "docs/ai-review.md")},
    **{f"{f} neu": ok(add(f)) for f in ("neu.xyz", "ohne_endung", "img/neu.jpg", ".github/workflows/x.yaml")},
}
T = [(f"grün: {n}", r) for n, r in GREEN.items()] + [(f"rot: {n}", not r) for n, r in RED.items()] + [
    ("Cache: Seite ohne Erhöhung fällt durch", not cache_ok(["index.html"], SW(158), SW(158))),
    ("Cache: Seite mit Erhöhung ok", cache_ok(["index.html"], SW(158), SW(159))),
]
for n, r in T:
    print("PASS" if r else "FAIL", n)
sys.exit(0 if all(r for _, r in T) else 1)
