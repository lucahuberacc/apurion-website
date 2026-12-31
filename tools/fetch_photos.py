"""Self-host the municipality photos (Wikimedia Commons) as small JPEGs in img/ph/<bfs>.jpg.

Why: the site hotlinked ~160 Wikimedia thumbnails (960 px). On phones they often load only partly or not at all
(many parallel requests to Wikimedia, which throttles hotlinking). Served from apurion.com they load fast and reliably.
Licences: Commons photos are CC BY / CC BY-SA or public domain; author and licence stay shown next to each photo
(m.ph.by / m.ph.lic / m.ph.page in data/demo.json), unchanged.

Downloads the 500 px thumbnail (a standard Wikimedia size) for every photo in data/zh.json that is not yet in img/ph,
politely (one at a time, pause, identifying User-Agent). build_demo.py then points m.ph.src to the local file."""
import importlib.util, json, os, re, sys, time, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "img", "ph")
UA = {"User-Agent": "apurion-data-bot/1.0 (https://apurion.com; photo mirror for municipality pages)"}
W = 500


def thumb(src):
    """Any Commons URL (original, thumb, thumb.wikimedia.org host, with ?utm…) → 500 px thumbnail on upload.wikimedia.org."""
    u = src.split("?")[0].replace("://thumb.wikimedia.org/", "://upload.wikimedia.org/")
    m = re.match(r"(https://upload\.wikimedia\.org/wikipedia/commons)/thumb/(\w/\w\w)/([^/]+)/[^/]+$", u)
    if m:
        base, h, name = m.groups()
    else:
        m = re.match(r"(https://upload\.wikimedia\.org/wikipedia/commons)/(\w/\w\w)/([^/]+)$", u)
        if not m:
            return None
        base, h, name = m.groups()
    ext = name.rsplit(".", 1)[-1].lower()
    suffix = ".jpg" if ext in ("tif", "tiff") else ".png" if ext == "svg" else ""
    return f"{base}/thumb/{h}/{name}/{W}px-{name}{suffix}"


def normalize(path, max_w=640, q=80):
    """Real JPEG (some Commons thumbnails are PNG), at most 640 px wide, quality 80. Needs Pillow; skipped without it."""
    try:
        from PIL import Image
    except ImportError:
        return
    im = Image.open(path)
    if im.format == "JPEG" and im.width <= max_w and os.path.getsize(path) < 120_000:
        return
    im = im.convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    im.save(path, "JPEG", quality=q, optimize=True, progressive=True)


def aargau():
    """Same photo source and licence filter as Zurich (load_photos in update-data.py) -> data/ag_photos.json."""
    path = os.path.join(ROOT, "data", "ag_photos.json")
    try:
        old = json.load(open(path))
    except (FileNotFoundError, ValueError):
        old = {}
    try:
        sys.path.insert(0, ROOT)        # update-data.py imports commute_all.py
        spec = importlib.util.spec_from_file_location("upd", os.path.join(ROOT, "update-data.py"))
        upd = importlib.util.module_from_spec(spec); spec.loader.exec_module(upd)
        fch = json.load(open(os.path.join(ROOT, "data", "features_ch.json")))["byBfs"]
        new = upd.load_photos(sorted((b for b, v in fch.items() if v.get("canton") == "ag"), key=int))
        if len(new) < 100:
            raise RuntimeError(f"only {len(new)} photos")
    except Exception as e:
        print("WARNING Aargau photos failed, keeping previous values:", repr(e)[:200])
        return old
    new = {**new, **old}            # a stored photo stays, so file, author and licence always belong together
    json.dump(new, open(path, "w"), ensure_ascii=False, separators=(",", ":"))
    return new


def main():
    photos = {**json.load(open(os.path.join(ROOT, "data", "zh.json")))["photos"], **aargau()}
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):   # bestehende Dateien ebenfalls normalisieren (idempotent)
        if f.endswith(".jpg"):
            normalize(os.path.join(OUT, f))
    ok = skip = fail = 0
    for b, ph in sorted(photos.items(), key=lambda kv: int(kv[0])):
        dst = os.path.join(OUT, f"{b}.jpg")
        if os.path.exists(dst) and os.path.getsize(dst) > 2000:
            skip += 1
            continue
        url = thumb(ph.get("src") or "")
        if not url:
            print("no thumb url", b, ph.get("src")); fail += 1; continue
        alt = (ph.get("src") or "").split("?")[0].replace("://thumb.wikimedia.org/", "://upload.wikimedia.org/")
        for attempt in range(3):
            if attempt == 2:   # Original schmaler als 500 px: Wikimedia vergrössert nicht → die bisherige URL nehmen
                url = alt
            try:
                data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
                if len(data) < 2000 or data[:3] not in (b"\xff\xd8\xff", b"\x89PN"):
                    raise ValueError(f"not an image ({len(data)} bytes)")
                open(dst, "wb").write(data)
                normalize(dst)
                ok += 1
                break
            except Exception as e:
                print("retry", b, attempt, e)
                time.sleep(5 * (attempt + 1))
        else:
            fail += 1
        time.sleep(0.5)
    print(f"photos: {ok} downloaded, {skip} already there, {fail} failed")
    if ok + skip < 20:
        sys.exit("too few photos")


if __name__ == "__main__":
    main()
