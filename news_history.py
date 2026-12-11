"""Monthly history of Zurich building applications per municipality, and the «building activity» map layer.

Used by build_news.py. Kept separate so it can be tested without network access.

data/news_history.json
  {"updated", "src", "srcUrl", "note", "first": first publication date seen in the source,
   "m": {BFS: {"YYYY-MM": {"n": all applications, "wb": new residential buildings, "er": of which replacement
                            new builds, "wn": dwellings stated in the text, "wnc": applications that state a number,
                            "p": 1 if the month is not fully covered (current month, or before the source starts)}}}}
  The source dataset starts in June 2022 (checked 11.12.2026). This file is our own record in case older publications drop out:
  months the source still contains are recomputed on every run, older months are kept as they are.

data/build_activity.json  (small file for the map layer in app.html)
  {"updated", "src", "srcUrl", "stockSrc", "from", "to",
   "m": {BFS: {"wb": new residential applications in the last 365 days, "stock": dwellings (BFS GWR),
               "k": wb per 1000 existing dwellings, "er": replacement new builds, "wn": dwellings stated}}}
An application is a planned project, not an approved or completed one. No price effect is implied.
"""
import datetime as dt
import json


def month_rows(rows):
    """rows: iterable of dicts {b, d (date), k (kind), h (facts dict), key}. Returns {b: {YYYY-MM: counts}}."""
    agg, seen = {}, set()
    for r in rows:
        if r["key"] in seen:
            continue
        seen.add(r["key"])
        c = agg.setdefault(r["b"], {}).setdefault(r["d"].strftime("%Y-%m"), {"n": 0, "wb": 0, "er": 0, "wn": 0, "wnc": 0})
        c["n"] += 1
        if r["k"] == "wohnbau":
            c["wb"] += 1
            if r["h"].get("a") == "replace":
                c["er"] += 1
            if r["h"].get("w"):
                c["wn"] += r["h"]["w"]; c["wnc"] += 1
    return agg


def merge_history(old, new, first, today):
    """old/new: {b: {month: counts}}. first: earliest publication date in the source (date).
    Months fully covered by the source replace the stored values; partial months are only written
    when nothing better is stored. The current month is always marked partial."""
    first_full = first.strftime("%Y-%m") if first.day == 1 else (first.replace(day=28) + dt.timedelta(days=4)).replace(day=1).strftime("%Y-%m")
    cur = today.strftime("%Y-%m")
    out = {b: dict(ms) for b, ms in (old or {}).items()}
    months_in_source = {m for ms in new.values() for m in ms}
    # a month the source fully covers but where a municipality had no application: record zero
    for b in set(out) | set(new):
        for m in months_in_source:
            if m >= first_full:
                new.setdefault(b, {}).setdefault(m, {"n": 0, "wb": 0, "er": 0, "wn": 0, "wnc": 0})
    for b, ms in new.items():
        dst = out.setdefault(b, {})
        for m, c in ms.items():
            partial = m < first_full or m == cur
            if partial and m in dst and not dst[m].get("p"):
                continue  # keep a complete month we recorded earlier
            if partial and m in dst and dst[m].get("p") and m != cur and dst[m]["n"] > c["n"]:
                continue  # the source window has moved on: keep the larger, earlier count
            dst[m] = dict(c, p=1) if partial else dict(c)
    return {b: dict(sorted(ms.items())) for b, ms in sorted(out.items())}


def activity(rows365, stock):
    """rows365: rows of the last 365 days; stock: {b: dwellings}. Returns {b: {...}} for the map layer."""
    out = {}
    for b in set(stock) | {r["b"] for r in rows365}:
        out[b] = {"wb": 0, "er": 0, "wn": 0}
    seen = set()
    for r in rows365:
        if r["key"] in seen or r["k"] != "wohnbau":
            continue
        seen.add(r["key"])
        o = out[r["b"]]; o["wb"] += 1
        if r["h"].get("a") == "replace":
            o["er"] += 1
        o["wn"] += r["h"].get("w") or 0
    for b, o in out.items():
        s = stock.get(b)
        o["stock"] = s
        o["k"] = round(o["wb"] / s * 1000, 3) if s else None
    return out


def write(path, obj):
    json.dump(obj, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
