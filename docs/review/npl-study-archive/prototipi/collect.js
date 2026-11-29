// NPL probe: reads identifying values in any context (window or worker). Study material only.
var NPL_FONTS = ["DejaVu Sans","DejaVu Serif","DejaVu Sans Mono","Noto Sans","Noto Serif","Noto Sans Mono",
  "Noto Color Emoji","Liberation Sans","Liberation Serif","Arial","Helvetica","Times New Roman","Courier New",
  "Verdana","Georgia","Ubuntu","Cantarell","Roboto","Comic Sans MS","Noto Sans CJK JP","Inter","Fira Sans"];
function nplHash(buf) {
  var b = buf instanceof Uint8Array ? buf : new Uint8Array(buf.buffer || buf, buf.byteOffset || 0, buf.byteLength);
  var h = 0x811c9dc5;
  for (var i = 0; i < b.length; i++) { h ^= b[i]; h = Math.imul(h, 0x01000193) >>> 0; }
  return ("0000000" + h.toString(16)).slice(-8);
}
function nplCanvas2d(c) {
  try {
    var x = c.getContext("2d");
    if (!x) return "no-2d";
    x.textBaseline = "top"; x.font = "14px 'Arial'"; x.fillStyle = "#f60"; x.fillRect(125, 1, 62, 20);
    x.fillStyle = "#069"; x.fillText("Cwm fjordbank glyphs vext quiz, \u{1F603}", 2, 15);
    x.fillStyle = "rgba(102,204,0,0.7)"; x.fillText("Cwm fjordbank glyphs vext quiz", 4, 45);
    var g = x.createLinearGradient(0, 0, 200, 0); g.addColorStop(0, "red"); g.addColorStop(1, "blue");
    x.fillStyle = g; x.beginPath(); x.arc(150, 70, 25, 0, Math.PI * 2); x.fill();
    var d = x.getImageData(0, 0, c.width, c.height).data;
    var w = x.measureText("Cwm fjordbank glyphs vext quiz").width;
    return nplHash(d) + "/w" + w.toFixed(4);
  } catch (e) { return "ERR " + e.name; }
}
function nplFonts(c) {
  try {
    var x = c.getContext("2d"), s = "mmmmmmmmmmlli1WQ@#é", out = [];
    var base = {};
    ["monospace", "serif", "sans-serif"].forEach(function (b) { x.font = "48px " + b; base[b] = x.measureText(s).width; });
    NPL_FONTS.forEach(function (f) {
      var found = ["monospace", "serif", "sans-serif"].some(function (b) {
        x.font = "48px '" + f + "'," + b; return Math.abs(x.measureText(s).width - base[b]) > 0.01;
      });
      if (found) out.push(f);
    });
    return out;
  } catch (e) { return "ERR " + e.name; }
}
function nplWebGL(c) {
  var r = {};
  try {
    var gl = c.getContext("webgl", {preserveDrawingBuffer: true});
    if (!gl) return "no-webgl";
    r.vendor = gl.getParameter(gl.VENDOR); r.renderer = gl.getParameter(gl.RENDERER);
    var dbg = gl.getExtension("WEBGL_debug_renderer_info");
    if (dbg) { r.uvendor = gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL); r.urenderer = gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL); }
    r.maxTex = gl.getParameter(gl.MAX_TEXTURE_SIZE); r.ext = (gl.getSupportedExtensions() || []).length;
    var vs = gl.createShader(gl.VERTEX_SHADER);
    gl.shaderSource(vs, "attribute vec2 p;varying vec2 v;void main(){v=p;gl_Position=vec4(p,0.,1.);}"); gl.compileShader(vs);
    var fs = gl.createShader(gl.FRAGMENT_SHADER);
    gl.shaderSource(fs, "precision mediump float;varying vec2 v;void main(){gl_FragColor=vec4(sin(v.x*7.3),cos(v.y*5.1),v.x*v.y,1.);}"); gl.compileShader(fs);
    var pr = gl.createProgram(); gl.attachShader(pr, vs); gl.attachShader(pr, fs); gl.linkProgram(pr); gl.useProgram(pr);
    var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, 0, 1, -0.7, 0.9, 0.9, 0.6, 0.2, -0.8]), gl.STATIC_DRAW);
    var l = gl.getAttribLocation(pr, "p"); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 0, 0);
    gl.clearColor(0.1, 0.2, 0.3, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.TRIANGLES, 0, 6);
    var px = new Uint8Array(64 * 64 * 4); gl.readPixels(0, 0, 64, 64, gl.RGBA, gl.UNSIGNED_BYTE, px);
    r.pix = nplHash(px);
  } catch (e) { r.err = e.name + " " + e.message; }
  return r;
}
async function nplGPU() {
  try {
    if (!self.navigator || !navigator.gpu) return "no-navigator.gpu";
    var a = await navigator.gpu.requestAdapter();
    if (!a) return "no-adapter";
    var i = a.info || {};
    return {vendor: i.vendor, arch: i.architecture, device: i.device, desc: i.description,
            feats: a.features ? a.features.size : null, maxBuf: a.limits ? a.limits.maxBufferSize : null};
  } catch (e) { return "ERR " + e.name; }
}
async function nplCollect(kind) {
  var n = self.navigator || {}, r = {kind: kind};
  try { r.ua = n.userAgent; r.platform = n.platform; r.hc = n.hardwareConcurrency; r.dm = n.deviceMemory;
    r.langs = n.languages ? Array.from(n.languages) : null; r.lang = n.language; r.gpc = n.globalPrivacyControl;
    r.conn = n.connection ? [n.connection.effectiveType, n.connection.rtt, n.connection.downlink].join(",") : null;
  } catch (e) { r.navErr = String(e); }
  try { var o = Intl.DateTimeFormat().resolvedOptions(); r.tz = o.timeZone; r.locale = o.locale;
    r.tzo = new Date(2026, 0, 15).getTimezoneOffset(); r.num = (1234567.891).toLocaleString(); } catch (e) { r.intlErr = String(e); }
  try { if (n.userAgentData) { r.brands = n.userAgentData.brands.map(function (b) { return b.brand + "/" + b.version; }).join(";");
      r.uaPlatform = n.userAgentData.platform;
      var he = await n.userAgentData.getHighEntropyValues(["platformVersion", "architecture", "model", "bitness", "fullVersionList", "uaFullVersion"]);
      r.he = [he.platformVersion, he.architecture, he.bitness, he.model, he.uaFullVersion,
              (he.fullVersionList || []).map(function (b) { return b.brand + "/" + b.version; }).join(";")].join("|"); }
  } catch (e) { r.uadErr = String(e); }
  if (typeof OffscreenCanvas !== "undefined") {
    r.oc2d = nplCanvas2d(new OffscreenCanvas(220, 100));
    r.ocfonts = nplFonts(new OffscreenCanvas(10, 10));
    r.ocgl = nplWebGL(new OffscreenCanvas(64, 64));
  } else r.oc2d = "no-OffscreenCanvas";
  r.gpu = await nplGPU();
  try { if (typeof FontFace !== "undefined") { var lf = [];
      for (var f of ["Roboto", "Inter", "Fira Sans", "Ubuntu", "Cantarell", "DejaVu Sans", "Liberation Sans", "Noto Sans"]) {
        try { await new FontFace("npl" + lf.length + Math.random().toString(36).slice(2), "local('" + f + "')").load(); lf.push(f); } catch (e) {} }
      r.localFonts = lf; } } catch (e) { r.localFonts = "ERR " + e; }
  try { var q = await navigator.storage.estimate(); r.quota = q.quota; } catch (e) { r.quota = "ERR " + e.name; }
  try { r.heap = self.performance && performance.memory ? performance.memory.jsHeapSizeLimit : null; } catch (e) {}
  return r;
}
