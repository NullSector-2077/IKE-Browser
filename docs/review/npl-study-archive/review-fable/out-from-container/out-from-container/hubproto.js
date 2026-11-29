// Prototype (study material): a site's shared worker from a file runs from a protected blob copy,
// still shared by every document of the site. Injected at document creation (main world).
// SECRET would come from I.K.E.'s per-session key; here a fixed test value.
(function () {
  'use strict';
  var NativeSW = self.SharedWorker, BC = self.BroadcastChannel, locks = navigator.locks;
  if (!NativeSW || !BC || !locks) return;
  var SECRET = "npl-test-7f3a", PRELUDE = "self.__npl_prelude = true;\n";
  function key(abs, name) { return SECRET + "|" + abs + "|" + name; }
  var known = new Map();                       // key -> blob URL this document can use
  var chan = new BC(SECRET);
  chan.onmessage = function (m) {
    var d = m.data || {};
    if (d.q && known.has(d.q)) chan.postMessage({a: d.q, url: known.get(d.q)});
    if (d.a && !known.has(d.a)) known.set(d.a, d.url);
  };
  function ask(k) {                            // another document of the site knows the URL?
    return new Promise(function (ok) {
      if (known.has(k)) return ok(known.get(k));
      var t = setTimeout(function () { chan.removeEventListener("message", h); ok(null); }, 60);
      function h(m) { if (m.data && m.data.a === k) { clearTimeout(t); chan.removeEventListener("message", h); ok(m.data.url); } }
      chan.addEventListener("message", h); chan.postMessage({q: k});
    });
  }
  function make(abs) {
    return URL.createObjectURL(new Blob([PRELUDE + "importScripts(" + JSON.stringify(abs) + ");"], {type: "text/javascript"}));
  }
  function tryConnect(url, name) {             // resolves with a connected native SharedWorker, or null on error
    return new Promise(function (ok) {
      var w = new NativeSW(url, name), done = false;
      w.addEventListener("error", function () { if (!done) { done = true; ok(null); } });
      // a live instance answers the handshake through its own message pump: use a timer instead of protocol
      setTimeout(function () { if (!done) { done = true; ok(w); } }, 120);
    });
  }
  function Facade(url, opts) {
    var name = typeof opts === "string" ? opts : (opts && opts.name) || "";
    var abs = new URL(url, location.href).href, k = key(abs, name);
    var mc = new MessageChannel(), self_ = this, queue = [];
    this.port = mc.port1; this.onerror = null;
    mc.port2.onmessage = function (m) { queue.push(m); };
    locks.request(k, function () {             // one document at a time decides for this worker
      return ask(k).then(function (u) {
        if (u) return tryConnect(u, name).then(function (w) { return w || null; }).then(function (w) {
          if (w) return w; known.delete(k); u = null; return null;
        }).then(function (w) {
          if (w) return w;
          var nu = make(abs); known.set(k, nu); return new NativeSW(nu, name);
        });
        var nu = make(abs); known.set(k, nu); return new NativeSW(nu, name);
      }).then(function (w) {
        w.port.onmessage = function (m) { mc.port2.postMessage(m.data, m.ports); };
        mc.port2.onmessage = function (m) { w.port.postMessage(m.data, m.ports); };
        queue.forEach(function (m) { w.port.postMessage(m.data, m.ports); }); queue = null;
        w.port.start();
      });
    });
  }
  self.SharedWorker = Facade;
})();
