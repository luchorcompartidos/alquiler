// Service worker genérico (estándar caja de apps): app instalable y apertura sin conexión.
// Copiar a la raíz del repo y cambiar PREFIJO y SHELL. No hace falta tocarlo en cada versión.
//
// Se registra desde la app como sw.js?v=<app-version> (sale de <meta name="app-version">):
//   navigator.serviceWorker.register("sw.js?v=" + encodeURIComponent(APP_VERSION))
// Cada Release cambia esa URL: el service worker se reinstala solo, arma una copia nueva y borra la vieja.
//
// Regla para que "al abrir después de una actualización ya cargue la última":
//   todo lo propio de la app (página, .js, .css) va PRIMERO A LA RED, revalidando la caché HTTP
//   (cache: "no-cache"; GitHub Pages guarda 10 min y si no, podía llegar una página nueva con un .js viejo).
//   La copia guardada se usa solo sin conexión. Los datos (Firebase, APIs) quedan fuera del service worker.

const PREFIJO = "alquiler-";                 // ej. "listas-"
const VERSION = PREFIJO + (new URL(self.location.href).searchParams.get("v") || "dev");
const SHELL = [                             // lo necesario para abrir sin conexión
  "./",
  "index.html",
  "manifest.webmanifest",
  "icono.svg",
  "icono-maskable.svg",
  "datos/indices.json",
];
// Hosts que maneja la propia app (no se interceptan)
const FUERA = ["googleapis.com", "firebaseio.com", "firebaseapp.com", "google.com", "api.github.com"];
// Bibliotecas externas con versión fija en la URL: primero caché (no cambian)
const CDN = ["www.gstatic.com", "cdn.jsdelivr.net", "cdnjs.cloudflare.com"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(VERSION)
      .then((cache) => cache.addAll(SHELL.map((u) => new Request(u, { cache: "reload" }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith(PREFIJO) && k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (FUERA.some((h) => url.hostname === h || url.hostname.endsWith("." + h))) return;

  if (CDN.includes(url.hostname)) {
    event.respondWith(
      caches.open(VERSION).then(async (cache) => {
        const hit = await cache.match(req);
        if (hit) return hit;
        const res = await fetch(req);
        if (res.ok) cache.put(req, res.clone());
        return res;
      })
    );
    return;
  }

  if (url.origin !== self.location.origin) return;

  const esPagina = req.mode === "navigate";
  event.respondWith(
    fetch(esPagina ? new Request(req.url, { cache: "no-cache", credentials: "same-origin" }) : new Request(req, { cache: "no-cache" }))
      .then((res) => {
        if (res.ok) {
          const copia = res.clone();
          caches.open(VERSION).then((c) => c.put(esPagina ? "index.html" : req, copia));
        }
        return res;
      })
      .catch(() =>
        caches.open(VERSION).then(async (c) =>
          (await c.match(esPagina ? "index.html" : req, { ignoreSearch: true })) ||
          (esPagina ? c.match("./") : null) ||
          new Response("", { status: 504 })
        )
      )
  );
});
