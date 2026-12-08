# Probe: which version of the start page is live on apurion.com (and how long it may be cached)?
import urllib.request
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)", "Cache-Control": "no-cache"}
for u in ["https://apurion.com/", "https://apurion.com/index.html", "https://apurion.com/sw.js"]:
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        b = r.read().decode("utf-8", "replace")
        print("LIVE", u, "| heroYield:", "function heroYield" in b, "| homeFeed:", "function homeFeed" in b,
              "| cache-control:", r.headers.get("Cache-Control"), "| age:", r.headers.get("Age"), "| last-modified:", r.headers.get("Last-Modified"))
        if u.endswith("sw.js"):
            print("LIVE sw cache name:", [l for l in b.splitlines() if "const CACHE" in l])
