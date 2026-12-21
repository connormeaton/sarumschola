// Offline support for the Sarum Schola web app.
// The page and its scripts are fetched fresh when online and served from cache when offline.
const CACHE = "schola-20261221155850";
const ASSETS = [
  "./", "index.html", "chant.js", "season.js", "psalter.js", "vulgate.js", "manifest.webmanifest",
  "samples/pipe_organ.js", "samples/church_organ.js", "samples/orchestral_harp.js",
  "fonts/EBGaramond.ttf", "fonts/EBGaramond-Italic.ttf", "fonts/CinzelDecorative-Regular.ttf",
  "icons/apple-touch-icon.png", "icons/icon-192.png", "icons/icon-512.png",
];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS.map(u => new Request(u, { cache: "reload" })))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.pathname.includes("/howto/")) return;              // the how-to videos page: not part of the app, never cached as it
  const fresh = req.mode === "navigate" || /\.(js|html)$/.test(url.pathname);
  if (fresh) {
    const key = req.mode === "navigate" ? "index.html" : req;
    e.respondWith(fetch(req.url, { cache: "no-cache" })
      .then(res => { if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(key, copy)); } return res; })   // never keep an error page as the offline copy
      .catch(() => caches.match(key)));
    return;
  }
  e.respondWith(caches.match(req).then(hit => hit || fetch(req)));
});
