"""What the first touch of each interface costs in a new empty frame (level off: the engine
alone), in the order the protection touches them and in the opposite order."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c

FIRST_TOUCH = r"""(function () {
  var names = %s, N = 40, out = {};
  var now = performance.now.bind(performance);
  for (var k = 0; k < N; k++) {
    var f = document.createElement('iframe'); document.body.appendChild(f); var w = f.contentWindow;
    for (var i = 0; i < names.length; i++) {
      var t = now(); var x = w[names[i]]; var p = x && x.prototype; var d = now() - t;
      out[names[i]] = (out[names[i]] || 0) + d;
    }
    f.remove();
  }
  for (var n in out) out[n] = Math.round(out[n] / N * 1000) / 1000;
  return JSON.stringify(out);
})()"""
ORDER = ["CanvasRenderingContext2D", "HTMLCanvasElement", "OffscreenCanvas", "OffscreenCanvasRenderingContext2D",
         "TextMetrics", "WebGLRenderingContext", "WebGL2RenderingContext", "VideoFrame", "GPU",
         "AudioBuffer", "AnalyserNode", "OfflineAudioContext", "AudioContext", "BaseAudioContext",
         "Navigator", "Screen", "Intl", "SpeechSynthesis", "Worker", "SharedWorker", "Blob", "URL",
         "FontFace", "Node", "Element", "Document", "DocumentFragment", "Range", "MutationObserver",
         "HTMLIFrameElement", "HTMLFrameElement", "HTMLObjectElement", "HTMLEmbedElement", "HTMLTableElement"]


def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 3000
    yield from c.load(view, c.SITE + "light.html")
    out["first"] = []
    for _ in range(3):
        out["first"].append(json.loads((yield from c.js(view, FIRST_TOUCH % json.dumps(ORDER)))))
    out["reversed"] = json.loads((yield from c.js(view, FIRST_TOUCH % json.dumps(ORDER[::-1]))))
