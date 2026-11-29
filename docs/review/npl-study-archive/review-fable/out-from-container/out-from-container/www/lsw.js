self.addEventListener("install", function () { self.skipWaiting(); });
self.addEventListener("activate", function (e) { e.waitUntil(self.clients.claim()); });
self.addEventListener("message", function (e) {
  fetch("/echo?from=service-worker-fetch").then(function (r) { return r.json(); }).then(function (j) {
    e.ports[0].postMessage({langs: navigator.languages, lang: navigator.language, intl: Intl.DateTimeFormat().resolvedOptions().locale, fetchAL: j.al}); });
});
self.addEventListener("fetch", function (e) { if (e.request.url.indexOf("via-sw") >= 0) e.respondWith(fetch(e.request)); });
