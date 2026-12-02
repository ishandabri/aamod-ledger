const sw: any = globalThis;
// @ts-ignore vite-plugin-pwa replaces this token during the production build.
sw.__precacheManifest = self.__WB_MANIFEST;

const STATIC_CACHE = "aamod-ledger-static-v1";
const META_CACHE = "aamod-ledger-meta-v1";
const UPDATE_MARKER = "/__aamod-sw-update-marker__";
const PRECACHE_URLS: string[] = Array.from(
  new Set<string>(
    (sw.__precacheManifest ?? []).map((entry: any) =>
      typeof entry === "string" ? entry : entry.url,
    ),
  ),
);

sw.addEventListener("install", (event: any) => {
  const isUpdate = Boolean(sw.registration.active);
  event.waitUntil(
    (async () => {
      const cache = await sw.caches.open(STATIC_CACHE);
      await cache.addAll(PRECACHE_URLS);
      const metadata = await sw.caches.open(META_CACHE);
      await metadata.put(UPDATE_MARKER, new Response(isUpdate ? "update" : "initial"));
      if (!isUpdate) await sw.skipWaiting();
    })(),
  );
});

sw.addEventListener("message", (event: any) => {
  if (event.data?.type === "SKIP_WAITING") sw.skipWaiting();
});

sw.addEventListener("activate", (event: any) =>
  event.waitUntil(
    (async () => {
      const metadata = await sw.caches.open(META_CACHE);
      const marker = await metadata.match(UPDATE_MARKER);
      const isUpdate = marker ? (await marker.text()) === "update" : false;
      await metadata.delete(UPDATE_MARKER);
      const cache = await sw.caches.open(STATIC_CACHE);
      const expected = new Set(PRECACHE_URLS.map((url) => new URL(url, sw.location.origin).href));
      await Promise.all((await cache.keys()).filter((request: Request) => !expected.has(request.url)).map((request: Request) => cache.delete(request)));
      await sw.clients.claim();
      const clients = await sw.clients.matchAll({
        type: "window",
        includeUncontrolled: true,
      });
      if (isUpdate) {
        clients.forEach((client: any) =>
          client.postMessage({ type: "AAMOD_SW_UPDATED" }),
        );
      }
    })(),
  ),
);

sw.addEventListener("fetch", (event: any) => {
  const url = new URL(event.request.url);
  if (
    event.request.method === "GET" &&
    url.origin === sw.location.origin &&
    !url.pathname.startsWith("/api/")
  ) {
    event.respondWith(
      sw.caches
        .match(event.request.mode === "navigate" ? "/index.html" : event.request)
        .then((cached: Response | undefined) => cached ?? fetch(event.request)),
    );
  }
});

sw.addEventListener("push", (event: any) => {
  let data: { title?: string; body?: string; url?: string } = {};
  try {
    data = event.data?.json() ?? {};
  } catch {
    data = {};
  }
  event.waitUntil(
    sw.registration.showNotification(data.title ?? "Ledger update", {
      body: data.body ?? "You have a ledger update.",
      data: { url: data.url ?? "/ledger" },
    }),
  );
});

sw.addEventListener("notificationclick", (event: any) => {
  event.notification.close();
  const url = new URL(
    event.notification.data?.url ?? "/ledger",
    sw.location.origin,
  ).href;
  event.waitUntil(
    sw.clients.matchAll({ type: "window", includeUncontrolled: true }).then(
      (clients: any[]) => {
        const existing = clients.find((client: any) => "focus" in client);
        if (existing) return existing.focus().then(() => existing.navigate(url));
        return sw.clients.openWindow(url);
      },
    ),
  );
});
