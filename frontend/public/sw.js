// Never cache authenticated data, stock or requests. Show an explicit offline screen.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) =>
  event.waitUntil(self.clients.claim()),
);
self.addEventListener("fetch", (event) => {
  if (
    event.request.mode !== "navigate" ||
    new URL(event.request.url).pathname !== "/"
  )
    return;
  event.respondWith(
    fetch(event.request).catch(
      () =>
        new Response(
          '<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><title>LifeLink</title><main style="font:18px/1.6 system-ui;margin:15vh auto;padding:24px;max-width:380px"><b style="color:#d81740">LifeLink</b><h2>Connection lost</h2><p>Connect to the internet to check current availability. For emergencies, contact your hospital immediately.</p><a href="/">Try again</a></main>',
          {
            headers: {
              "Content-Type": "text/html; charset=utf-8",
              "Cache-Control": "no-store",
            },
          },
        ),
    ),
  );
});
