function info(k) { return fetch("/echo?from=" + k + "-worker-fetch").then(function (r) { return r.json(); }).then(function (j) {
  return {langs: navigator.languages, lang: navigator.language, intl: Intl.DateTimeFormat().resolvedOptions().locale, fetchAL: j.al}; }); }
var k = new URL(self.location.href).searchParams.get("k");
if (k === "shared") onconnect = function (e) { var p = e.ports[0]; info(k).then(function (r) { p.postMessage(r); }); };
else info(k).then(function (r) { postMessage(r); });
