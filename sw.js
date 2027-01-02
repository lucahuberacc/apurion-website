// apurion service worker: makes the site installable and usable offline.
// Pages and data: network first (always fresh when online), cache as fallback.
// Map tiles and libraries: cache first. Calls to routing/timetable/search services are never cached.
const CACHE = "apurion-v284";
const SHELL = ["/", "/index.html", "/data/demo.json", "/data/demo_ag.json", "/data/schools.json", "/demo-i18n.js", "/kaufen.js", "/netz.js", "/hypothek.js", "/kosten.js", "/leisten.js", "/rechnung.js", "/verkaufen.js", "/ratgeber.js", "/frage.js", "/regler.js", "/data/rents.json", "/app.html", "/prefs.html", "/prognose.html", "/rendite.html", "/macro.html", "/manifest.webmanifest", "/favicon.svg", "/icons/icon-192.png", "/icons/kantone/zh.svg", "/icons/kantone/ag.svg", "/icons/kantone/bl.svg", "/icons/kantone/ge.svg", "/icons/kantone/tg.svg",
  "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css", "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => Promise.all(SHELL.map(u => c.add(u).catch(() => {})))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
const LIVE = /routing\.openstreetmap|transport\.opendata|api3\.geo\.admin|valhalla/;
const STATIC = /unpkg\.com|tile\.openstreetmap|basemaps|wmts|upload\.wikimedia\.org|\/img\/(ph|how)\//;   // photos never change under the same name (new cache version on change)
self.addEventListener("fetch", e => {
  const r = e.request;
  if (r.method !== "GET" || LIVE.test(r.url)) return;
  if (STATIC.test(r.url)) {
    e.respondWith(caches.match(r).then(hit => hit || fetch(r).then(res => {
      if (res.ok || res.type === "opaque") { const c = res.clone(); caches.open(CACHE).then(k => k.put(r, c)); }
      return res;
    })));
    return;
  }
  if (new URL(r.url).origin !== location.origin) return;
  // Revalidate with the server (ETag) instead of using the browser's 10-minute HTTP cache: otherwise a new page can run with an old
  // translation file or old data right after a deploy.
  const fresh = r.mode === "navigate" ? new Request(r.url, { cache: "no-cache", credentials: "same-origin" }) : new Request(r, { cache: "no-cache" });
  e.respondWith(fetch(fresh).then(res => {
    if (res.ok) { const c = res.clone(); caches.open(CACHE).then(k => k.put(r, c)); }
    return res;
  }).catch(() => caches.match(r).then(hit => hit || caches.match("/index.html"))));
});
