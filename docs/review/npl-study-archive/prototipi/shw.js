importScripts("collect.js");
onconnect = function (e) { var p = e.ports[0]; p.onmessage = async function () { p.postMessage(await nplCollect("shared-file")); }; p.start(); };
