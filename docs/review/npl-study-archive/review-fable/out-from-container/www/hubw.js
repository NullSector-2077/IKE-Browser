// the site's own shared worker script (stand-in): one id per instance, counts connections
var ID = Math.random().toString(36).slice(2, 8), N = 0;
onconnect = function (e) { N++; var p = e.ports[0]; p.onmessage = function () { p.postMessage({id: ID, n: N, loc: String(self.location).slice(0, 30), prot: self.__npl_prelude === true}); }; p.start(); };
