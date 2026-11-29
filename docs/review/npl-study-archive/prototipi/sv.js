importScripts("collect.js");
self.addEventListener("install", function () { self.skipWaiting(); });
self.addEventListener("activate", function (e) { e.waitUntil(self.clients.claim()); });
self.addEventListener("message", function (e) { e.waitUntil(nplCollect("service-file").then(function (r) { e.source.postMessage(r); })); });
