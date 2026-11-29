importScripts("collect.js");
onmessage = async function (e) {
  var r = await nplCollect("dw-file");
  if (e.data === "nest") {
    try {
      var nw = new Worker("nw.js");
      r.nested = await new Promise(function (ok) { nw.onmessage = function (m) { ok(m.data); }; nw.onerror = function (er) { ok("ERR " + er.message); }; nw.postMessage(1); setTimeout(function(){ok("timeout")}, 15000); });
    } catch (er) { r.nested = "ERR " + er; }
  }
  postMessage(r);
};
