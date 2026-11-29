importScripts("collect.js");
onmessage = async function () { postMessage(await nplCollect("nested-file")); };
