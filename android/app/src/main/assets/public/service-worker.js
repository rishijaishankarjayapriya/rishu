"use strict";
/* Rishu service worker — versioned shell cache tied to the app release.
   Bump VERSION with every release: old rishu-shell-* caches are deleted on
   activate, clients get an update toast (resilience.js), never a forced
   reload. Precaching is per-file fault-tolerant so one missing asset
   (e.g. privacy.html before it ships) can never break offline install. */
const VERSION = "1.0.0-rc.10";
const CACHE = "rishu-shell-" + VERSION;
const SHELL = ["./", "index.html", "privacy.html", "styles.css?v=gate10", "resilience.js?v=gate10",
  "language.js?v=gate10", "presence.js?v=gate10", "app.js?v=gate10", "parity.js?v=gate10", "workflows.js?v=gate10", "upgrade.js?v=gate10", "billing.js?v=gate10",
  "character-img.js?v=gate10", "icons.js?v=gate10", "auth.js?v=gate10", "autopay.js?v=gate10", "character3d.js?v=gate10", "manifest.webmanifest",
  "character.svg", "icons/icon.svg", "icons/icon-maskable.svg"];
const OFFLINE_HTML = "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">" +
  "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">" +
  "<title>Rishu — offline</title><body style=\"font-family:system-ui,sans-serif;" +
  "background:#0b0b0f;color:#f4f4f6;display:grid;place-items:center;min-height:100dvh;margin:0;text-align:center;padding:24px\">" +
  "<main><p style=\"font-size:56px;margin:0\">👽</p><h1>Rishu is offline</h1>" +
  "<p>Your data is safe on this device. Reconnect and try again.</p>" +
  "<button onclick=\"location.reload()\" style=\"font:inherit;font-weight:700;padding:12px 22px;" +
  "border:0;border-radius:999px;background:#2f6bff;color:#fff;cursor:pointer\">Retry</button></main>";

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => Promise.allSettled(SHELL.map((url) => cache.add(url))))
      .then(() => self.skipWaiting())
  );
});
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k.startsWith("rishu-shell-") && k !== CACHE)
            .map((k) => caches.delete(k))))
      .then(() => {
        if (self.registration.navigationPreload) {
          return self.registration.navigationPreload.enable().catch(() => {});
        }
      })
      .then(() => self.clients.claim())
  );
});
self.addEventListener("message", (event) => {
  if (event.data && event.data.type === "SKIP_WAITING") self.skipWaiting();
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET" || req.headers.has("range")) return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return; /* CDN etc.: network only */

  if (req.mode === "navigate") {
    /* Network-first so updates land fast; cached shell / offline page as fallback. */
    event.respondWith((async () => {
      try {
        const preload = await event.preloadResponse;
        const fresh = preload || await fetch(req);
        if (fresh && fresh.ok) {
          const copy = fresh.clone();
          caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        }
        return fresh;
      } catch (err) {
        return (await caches.match(req)) ||
               (await caches.match("index.html")) ||
               new Response(OFFLINE_HTML, {
                 status: 503,
                 headers: { "Content-Type": "text/html; charset=utf-8" }
               });
      }
    })());
    return;
  }

  /* Static assets: stale-while-revalidate. */
  event.respondWith(
    caches.match(req).then((cached) => {
      const network = fetch(req)
        .then((response) => {
          if (response && response.ok && response.type === "basic") {
            const copy = response.clone();
            caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
          }
          return response;
        })
        .catch(() => cached);
      return cached || network;
    })
  );
});
