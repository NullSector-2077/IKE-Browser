class P extends AudioWorkletProcessor {
  constructor() { super(); var g = [];
    try { g = Object.getOwnPropertyNames(globalThis); } catch (e) {}
    this.port.postMessage({kind: "audioworklet", hasNavigator: typeof navigator !== "undefined",
      hc: typeof navigator !== "undefined" ? navigator.hardwareConcurrency : null,
      ua: typeof navigator !== "undefined" ? navigator.userAgent : null, sampleRate: sampleRate, nGlobals: g.length,
      tz: (function(){try{return Intl.DateTimeFormat().resolvedOptions().timeZone}catch(e){return "ERR"}})()}); }
  process(inputs, outputs) { var o = outputs[0][0], i = inputs[0] && inputs[0][0];
    for (var k = 0; k < o.length; k++) o[k] = i ? Math.tanh(i[k] * 3.3) : 0; return true; }
}
registerProcessor("npl-p", P);
