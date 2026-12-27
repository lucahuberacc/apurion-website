#!/usr/bin/env python3
"""Ampel für Pull Requests (Regeln: AGENTS.md).
python3 tools/pr_zone.py [basis]          gibt GRÜN oder ROT mit Gründen aus (Exit immer 0)
python3 tools/pr_zone.py --cache [basis]  Exit 1, wenn Seiten geändert sind, aber CACHE in sw.js nicht erhöht ist
"""
import re, subprocess, sys

MAX_LINES = 200
PAGES = {"index.html", "app.html", "prefs.html", "prognose.html", "rendite.html", "macro.html", "demo-i18n.js"}
RED = [
    (r"^\.github/", "Workflow"),
    (r"^(AGENTS|CLAUDE)\.md$|^\.claude/", "Regeln der Agents"),
    (r"^(CNAME|LICENSE|robots\.txt|\.nojekyll)$", "Domain, Lizenz oder Auffindbarkeit"),
    (r"^tools/(pr_zone|check_)|_test\.py$|^uat/", "Prüfung oder Test"),
    (r"^(forecast|value|ag)_model\.py$|^build_(m2|invest|rates|esg)\.py$", "Berechnung oder Modell"),
]
# neue Tests sind erwünscht: nur Änderungen an bestehenden sind rot
NEW_OK = re.compile(r"_test\.py$|^uat/")


def zone(changes):
    """changes: Liste (status, datei, zeilen). Gibt die Gründe für ROT zurück; leer = GRÜN."""
    why = []
    for st, f, _ in changes:
        if st == "D":
            why.append(f"{f}: Datei gelöscht")
        for pat, label in RED:
            if re.search(pat, f) and not (st == "A" and NEW_OK.search(f)):
                why.append(f"{f}: {label}")
                break
    n = sum(c for _, f, c in changes if not f.startswith("data/"))
    if n > MAX_LINES:
        why.append(f"{n} geänderte Zeilen (Grenze {MAX_LINES})")
    return why


def cache_no(text):
    m = re.search(r'CACHE\s*=\s*"apurion-v(\d+)"', text)
    return int(m.group(1)) if m else -1


def cache_ok(files, old, new):
    return not (PAGES & set(files)) or cache_no(new) > cache_no(old)


def git(*a):
    return subprocess.run(["git", "-c", "core.quotepath=false", *a], check=True, capture_output=True, text=True).stdout


def main():
    args = [a for a in sys.argv[1:] if a != "--cache"]
    base = args[0] if args else "origin/main"
    rng = f"{base}...HEAD"
    lines = {}
    for row in git("diff", "--no-renames", "--numstat", rng).splitlines():
        a, d, f = row.split("\t", 2)
        lines[f] = sum(int(x) for x in (a, d) if x != "-")
    ch = []
    for row in git("diff", "--no-renames", "--name-status", rng).splitlines():
        st, f = row.split("\t", 1)
        ch.append((st[0], f, lines.get(f, 0)))
    if "--cache" in sys.argv:
        ok = cache_ok([f for _, f, _ in ch], git("show", f"{base}:sw.js"), git("show", "HEAD:sw.js"))
        print("Cache-Version: ok" if ok else "Cache-Version: Seite geändert, aber CACHE in sw.js ist nicht höher als auf main")
        sys.exit(0 if ok else 1)
    why = zone(ch)
    print("ROT – Luca entscheidet" if why else "GRÜN – darf nach Prüfung durch eine andere KI gemergt werden")
    for w in why:
        print(" -", w)


if __name__ == "__main__":
    main()
