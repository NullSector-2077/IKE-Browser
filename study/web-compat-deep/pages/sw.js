importScripts('/facts.js');
self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });
self.addEventListener('message', function (e) {
  var port = e.ports[0];
  fetch('/from-sw?' + Date.now()).catch(function () {}).then(function () {
    return ikeStudyHigh(self);
  }).then(function (h) { var f = ikeStudyFacts(self); f.high = h; port.postMessage(f); });
});
