onconnect = function (e) { var p = e.ports[0], out = {loc: String(self.location).slice(0, 12)};
  try { importScripts("hubw-lib.js"); out.importRel = "ok"; } catch (x) { out.importRel = String(x).slice(0, 90); }
  fetch("echo?from=relw").then(function () { out.fetchRel = "ok"; }, function (x) { out.fetchRel = String(x).slice(0, 90); }).then(function () { p.postMessage(out); }); };
