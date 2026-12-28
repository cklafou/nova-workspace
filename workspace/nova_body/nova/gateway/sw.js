// @nova: Provide an offline connection notice and open the app from discreet alerts without caching personal data.
"use strict";
self.addEventListener("install", (event) =>
  event.waitUntil(self.skipWaiting()),
);
self.addEventListener("activate", (event) =>
  event.waitUntil(self.clients.claim()),
);
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(
    (async () => {
      const tabs = await self.clients.matchAll({
        type: "window",
        includeUncontrolled: true,
      });
      if (tabs.length) await tabs[0].focus();
      else await self.clients.openWindow("/");
    })(),
  );
});
self.addEventListener("fetch", (event) => {
  if (event.request.mode !== "navigate" || event.request.method !== "GET")
    return;
  event.respondWith(
    fetch(event.request).catch(
      () =>
        new Response(
          '<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><title>Observatory</title>' +
            '<body style="background:#0a0e1c;color:#dceaff;font:17px/1.6 system-ui;padding:8vw">' +
            "<h1>Observatory</h1><p>Can’t reach your PC. Check Tailscale and make sure Observatory Phone is open on the PC.</p>" +
            '<a href="/" style="color:#8ce5d6">Try again</a></body>',
          {
            status: 503,
            headers: {
              "Content-Type": "text/html; charset=utf-8",
              "Cache-Control": "no-store",
            },
          },
        ),
    ),
  );
});
