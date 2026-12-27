#!/usr/bin/env python3
"""Ampel für Pull Requests (Regeln: AGENTS.md). Positivliste: Was hier nicht ausdrücklich erlaubt ist, ist ROT.
python3 tools/pr_zone.py [basis]          gibt GRÜN oder ROT mit Gründen aus (Exit immer 0)
python3 tools/pr_zone.py --cache [basis]  Exit 1, wenn Seiten geändert sind, aber CACHE in sw.js nicht erhöht ist
"""
import re, subprocess, sys

MAX_LINES = 200
HTML = {"index.html", "app.html", "prefs.html", "prognose.html", "rendite.html", "macro.html"}
PAGES = HTML | {"demo-i18n.js"}
NEW_TEST = re.compile(r"uat/[a-z0-9_]+_check\.js|tools/[a-z0-9_]+_test\.py")
CACHE = re.compile(r'const CACHE = "apurion-v(\d+)";')
# nur Werte dieser Eigenschaften dürfen sich ändern; Selektoren, Reihenfolge und alles andere bleiben gleich
STYLE = re.compile(r"(?<![\w-])((?:(?:padding|margin)(?:-(?:top|right|bottom|left))?|gap|border-radius|font-weight)\s*:)([^;{}]*)")


def value_ok(v):
    """Kleine, sichtbare Werte: 0–48px, 0–3rem/em, Schriftstärke 400–900. Farben sind nicht dabei (könnten Text verstecken)."""
    for t in v.replace("!important", "").split():
        m = re.fullmatch(r"(\d+(?:\.\d+)?)(px|rem|em)?", t)
        if not m:
            return False
        n = float(m[1])
        if not (n <= {"px": 48, "rem": 3, "em": 3}[m[2]] if m[2] else n == 0 or 400 <= n <= 900):
            return False
    return bool(v.strip())


BLOCK = re.compile(r"(<!--.*?-->|<script\b.*?</script>)|(<style\b[^>]*>)(.*?)(</style>)", re.S | re.I)


def cache_no(text):
    m = CACHE.search(text)
    return int(m.group(1)) if m else -1


def look_only(old, new):
    """True, wenn sich zwischen zwei Seiten nur erlaubte Darstellungswerte in <style> unterscheiden."""
    def split(html):
        vals = []
        css = lambda c: STYLE.sub(lambda m: (vals.append(m[2]), m[1])[1], c)
        rest = BLOCK.sub(lambda m: m[1] or m[2] + css(m[3]) + m[4], html)
        return rest, vals
    (a, va), (b, vb) = split(old), split(new)
    return a == b and len(va) == len(vb) and not any(x != y and not value_ok(y) for x, y in zip(va, vb))


def green(st, f, mode, old, new):
    if mode != "100644":
        return False
    if st == "A":
        return bool(NEW_TEST.fullmatch(f))
    if st != "M":
        return False
    if f == "sw.js":
        return CACHE.sub("", old, count=1) == CACHE.sub("", new, count=1) and cache_no(new) > cache_no(old) > 0
    return f in HTML and look_only(old, new)


def zone(changes, lines=0):
    """changes: Liste (status, datei, modus, alt, neu). Gibt die Gründe für ROT zurück; leer = GRÜN."""
    why = [f"{c[1]}: nicht eindeutig unkritisch" for c in changes if not green(*c)]
    if lines > MAX_LINES:
        why.append(f"{lines} geänderte Zeilen (Grenze {MAX_LINES})")
    return why or ([] if changes else ["keine Änderung gefunden"])


def cache_ok(files, old, new):
    return not (PAGES & set(files)) or cache_no(new) > cache_no(old)


def git(*a):
    return subprocess.run(["git", *a], check=True, capture_output=True).stdout.decode("utf-8", "replace")


def main():
    args = [a for a in sys.argv[1:] if a != "--cache"]
    base = args[0] if args else "origin/main"
    start = git("merge-base", base, "HEAD").strip()
    parts = git("diff", "--raw", "-z", "--no-renames", "--abbrev=40", start, "HEAD").split("\0")
    changes = []
    for meta, f in zip(parts[::2], parts[1::2]):
        _, mode, a, b, st = meta.split()
        text = f in HTML or f == "sw.js"
        changes.append((st, f, mode, git("cat-file", "blob", a) if text and st == "M" else "",
                        git("cat-file", "blob", b) if text and st == "M" else ""))
    if "--cache" in sys.argv:
        ok = cache_ok([c[1] for c in changes], git("show", f"{base}:sw.js"), git("show", "HEAD:sw.js"))
        print("Cache-Version: ok" if ok else "Cache-Version: Seite geändert, aber CACHE in sw.js ist nicht höher als auf main")
        sys.exit(0 if ok else 1)
    lines = sum(int(x) for row in git("diff", "--no-renames", "--numstat", start, "HEAD").splitlines()
                for x in row.split("\t")[:2] if x != "-")
    why = zone(changes, lines)
    print("ROT – Diff mit der Liste in AGENTS.md vergleichen" if why else "GRÜN – eindeutig unkritisch, mergen sobald die Tests grün sind")
    for w in why:
        print(" -", w)


if __name__ == "__main__":
    main()
