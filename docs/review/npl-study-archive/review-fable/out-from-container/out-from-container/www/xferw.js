var ID = Math.random().toString(36).slice(2, 8), N = 0;
onconnect = function (e) { N++; var p = e.ports[0]; p.onmessage = function (m) { var d = m.data; p.postMessage({id: ID, n: N, gotStream: !!(d && d.s && typeof d.s.getReader === "function"), prot: self.__npl_prelude === true}); }; p.start(); };
