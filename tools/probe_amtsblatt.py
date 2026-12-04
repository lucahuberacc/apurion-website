# Probe: which public URL shows a single publication from the Zurich official gazette (Amtsblatt)?
import urllib.request, json, re
UA = {"User-Agent": "apurion-data-bot/1.0 (+https://apurion.com)"}
d = json.load(open("data/news.json")); it = None
pid = "1d3e0441-732a-4d26-918b-2eb3ee43d55f"
for u in [f"https://amtsblatt.zh.ch/api/v1/publications/{pid}", f"https://www.amtsblattportal.ch/api/v1/publications/{pid}",
          f"https://www.amtsblattportal.ch/api/v1/publications/{pid}/xml", f"https://amtsblatt.zh.ch/api/v1/publications/{pid}/xml",
          "https://amtsblatt.zh.ch/", "https://www.amtsblattportal.ch/"]:
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40); b = r.read()
        t = b[:4000].decode("utf-8", "replace")
        print("OK", r.status, u, r.headers.get("content-type"), "|", re.sub(r"\s+", " ", t)[:700])
        print("   hashroutes:", sorted(set(re.findall(r"#!/[a-z/]+", b.decode("utf-8","replace"))))[:15])
    except Exception as e:
        print("ERR", u, e)
