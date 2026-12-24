const shell = "pasovao-shell-1";
self.oninstall = (e) =>
  e.waitUntil(
    (async () => {
      const cache = await caches.open(shell),
        response = await fetch("/");
      const html = await response.clone().text();
      await cache.addAll([
        "/icon.svg",
        "/manifest.webmanifest",
        ...Array.from(html.matchAll(/"(\/assets\/[^"]+)"/g), (m) => m[1]),
      ]);
      await cache.put("/", response);
    })(),
  );
self.onfetch = (e) => {
  const u = new URL(e.request.url);
  if (
    u.origin === location.origin &&
    (["/", "/icon.svg", "/manifest.webmanifest"].includes(u.pathname) ||
      u.pathname.startsWith("/assets/"))
  )
    e.respondWith(
      fetch(e.request).catch(() =>
        caches.open(shell).then((c) => c.match(e.request)),
      ),
    );
};
