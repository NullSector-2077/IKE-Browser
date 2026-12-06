importScripts('/facts.js');
onconnect = function (e) {
  var p = e.ports[0];
  ikeStudyHigh(self).then(function (h) { var f = ikeStudyFacts(self); f.high = h; p.postMessage(f); });
};
