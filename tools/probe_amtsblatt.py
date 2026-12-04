# Probe: public URL for a single Amtsblatt publication (PDF endpoint and the web app's route for a publication).
import urllib.request, re
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
pid = "1d3e0441-732a-4d26-918b-2eb3ee43d55f"
def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60); return r.status, r.headers.get("content-type"), r.read()
for u in [f"https://amtsblatt.zh.ch/api/v1/publications/{pid}/pdf"]:
    try:
        s, ct, b = get(u); print("OK", s, u, ct, len(b), b[:8])
    except Exception as e: print("ERR", u, e)
s, ct, b = get("https://amtsblatt.zh.ch/"); html = b.decode("utf-8", "replace")
js = re.findall(r'src="([^"]+\.js)"', html); print("JS", js[:10])
for j in js:
    u = j if j.startswith("http") else "https://amtsblatt.zh.ch/" + j.lstrip("/")
    try:
        t = get(u)[2].decode("utf-8", "replace")
    except Exception as e:
        print("ERR", u, e); continue
    hits = sorted(set(re.findall(r'["\'`](/?#?!?/?[a-z\-/]*publications?/[a-z\-/:]*detail[a-z\-/:]*)["\'`]', t)))
    hits2 = sorted(set(re.findall(r'[a-z\-/]{0,40}detail/:[a-zA-Z]+', t)))
    print("ROUTES", u, hits[:20], hits2[:20])
