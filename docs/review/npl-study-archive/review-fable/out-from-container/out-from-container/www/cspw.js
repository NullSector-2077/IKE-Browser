onconnect = function (e) { var p = e.ports[0];
  fetch(self.origin + "/echo?from=cspw").then(function () { return "fetch ALLOWED"; }, function (x) { return "fetch blocked by the worker's own policy"; }).then(function (r) {
    p.postMessage({connect: r, prot: self.__npl_prelude === true, loc: String(self.location).slice(0, 12)}); }); };
