importScripts('/facts.js');
ikeStudyHigh(self).then(function (h) { var f = ikeStudyFacts(self); f.high = h; postMessage(f); });
