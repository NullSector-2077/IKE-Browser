"""Two read-backs that gave the engine's real values at every level (the EPL
study of 2026-11-28, docs/review/worker-guard-study.md), now with the site's
noise:

- a VideoFrame made from a canvas, encoded by a VideoEncoder: its chunks were
  those of the real picture (the frame is now made from the canvas's exported,
  noisy copy, as toDataURL gives it);
- the samples an AudioWorkletNode reads: they were the engine's own (they now
  arrive through a GainNode of the site's tiny factor, as Brave does).

Each one differs from Off at Balanced, Kontrol and Maximum, is the same twice
in a session and differs in another session; the page's own use of them still
works (the frame is a VideoFrame, connect returns its destination, disconnect
works and still refuses what was never connected).
"""

import http.server
import json
import threading

import fp_audit
import pytest

PAGE = r"""<!doctype html><title>m</title><body><script>
function h(a){var x=2166136261;for(var i=0;i<a.length;i++){x^=a[i];x=Math.imul(x,16777619)}return (x>>>0).toString(16)}
function draw(){var c=document.createElement('canvas');c.width=64;c.height=32;var g=c.getContext('2d');
 var gr=g.createLinearGradient(0,0,64,32);gr.addColorStop(0,'#f60');gr.addColorStop(1,'#069');g.fillStyle=gr;g.fillRect(0,0,64,32);
 g.fillStyle='rgba(102,204,0,0.7)';g.font='14px sans-serif';g.fillText('Cwm fjord',2,20);return c}
async function run(){
 var r={}, c=draw();
 try{var vf=new VideoFrame(c,{timestamp:0});r.isFrame=(vf instanceof VideoFrame)&&VideoFrame.name==='VideoFrame'&&
   /\[native code\]/.test(Function.prototype.toString.call(VideoFrame))&&vf.codedWidth===64;vf.close()}catch(e){r.isFrame='err '+e.name}
 try{
  var chunks=[];var enc=new VideoEncoder({output:function(ch){var b=new Uint8Array(ch.byteLength);ch.copyTo(b);chunks.push(b)},error:function(e){r.encoder='err '+e}});
  enc.configure({codec:'vp8',width:64,height:32,bitrate:200000,framerate:30});
  var f=new VideoFrame(c,{timestamp:0});enc.encode(f,{keyFrame:true});f.close();await enc.flush();
  var all=[];chunks.forEach(function(b){for(var i=0;i<b.length;i++)all.push(b[i])});r.encoder=chunks.length?h(all):'none'}catch(e){r.encoder='err '+e.name}
 try{var ac=new OfflineAudioContext(1,128*64,44100);await ac.audioWorklet.addModule(URL.createObjectURL(new Blob(["var s=[],sent=0;registerProcessor('t',class extends AudioWorkletProcessor{process(i){var a=i[0]&&i[0][0];if(a&&s.length<2048){for(var k=0;k<a.length;k++)s.push(a[k])}if(!sent&&s.length>=2048){sent=1;var x=0;for(var k=0;k<s.length;k++)x+=Math.abs(s[k]);this.port.postMessage(String(x))}return true}})"],{type:'text/javascript'})));
  var n=new AudioWorkletNode(ac,'t');var got=new Promise(function(ok){n.port.onmessage=function(e){ok(e.data)}});
  var o=ac.createOscillator();o.type='triangle';o.frequency.value=10000;var cmp=ac.createDynamicsCompressor();o.connect(cmp);
  r.connectReturns=(cmp.connect(n)===n);
  var spare=ac.createGain();spare.connect(n);spare.disconnect(n);
  try{spare.disconnect(n);r.refused='no'}catch(e){r.refused=e.name}
  n.connect(ac.destination);o.start();await ac.startRendering();
  r.worklet=await Promise.race([got,new Promise(function(ok){setTimeout(function(){ok('timeout')},3000)})])}catch(e){r.worklet='err '+e.name}
 return r}
window.__run=function(){return run().then(function(r){return JSON.stringify(r)})};
</script></body>"""

STEPS = r'''
import json
from PyQt6.QtCore import QUrl
def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    for key in ("a", "b"):
        done = {}
        view.page().loadFinished.connect(lambda ok, d=done: d.setdefault("ok", ok))
        view.load(QUrl(URL + "?" + key))
        while "ok" not in done:
            yield 20
        yield 300
        res = {}
        view.page().runJavaScript("window.__run().then(function(r){window.R=r});1", 0, lambda r: None)
        for _ in range(300):
            view.page().runJavaScript("window.R||''", 0, lambda r, res=res: res.__setitem__("r", r))
            yield 50
            if res.get("r"):
                break
        out[key] = res.get("r") or ""
'''


@pytest.fixture
def site():
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d/" % srv.server_address[1]
    srv.shutdown()


def session(run_ike, url, level):
    out = run_ike("URL = %r\n" % url + STEPS, settings={"shield_level": level},
                  env={"QTWEBENGINE_CHROMIUM_FLAGS": fp_audit.GL_FLAGS}, timeout=200)
    a, b = json.loads(out["a"]), json.loads(out["b"])
    assert a == b, (level, a, b)                     # the same twice in a session
    return a


def test_video_encoder_and_audio_worklet_get_the_noise(run_ike, site):
    off = session(run_ike, site, "off")
    if not isinstance(off.get("encoder"), str) or off["encoder"].startswith(("err", "none")):
        pytest.skip("no VideoEncoder here (%s): not verified" % off.get("encoder"))
    assert off["worklet"] not in ("timeout",) and not off["worklet"].startswith("err"), off
    for level in ("balanced", "strict", "maximum"):
        one = session(run_ike, site, level)
        assert one["isFrame"] is True and one["connectReturns"] is True, (level, one)
        assert one["refused"] == "InvalidAccessError", (level, one)     # as the engine answers
        assert one["encoder"] != off["encoder"], (level, "the encoder's chunks are the real picture's")
        assert one["worklet"] != off["worklet"], (level, "the worklet read the real samples")
        assert abs(float(one["worklet"]) / float(off["worklet"]) - 1) < 0.002, (level, one["worklet"])
        if level == "balanced":
            two = session(run_ike, site, level)
            assert two["encoder"] != one["encoder"] and two["worklet"] != one["worklet"], "the same in two sessions"
