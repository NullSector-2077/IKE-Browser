import "./collect-mod.mjs";
self.onmessage = async function () { postMessage(await self.nplCollect("module-file")); };
