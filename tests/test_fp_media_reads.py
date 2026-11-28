"""Two read-backs that gave the engine's real values at every level (the EPL
study of 2026-11-28, docs/review/worker-guard-study.md), now with the site's
noise:

- a VideoFrame made from a canvas, encoded by a VideoEncoder: its chunks were
  those of the real picture (the frame is now made from the canvas's exported,
  noisy copy, as toDataURL gives it);
- the samples an AudioWorkletNode reads: they were the engine's own (they now
  arrive through a GainNode of the site's tiny factor, as Brave does).

The review of the fix: the same for an ImageBitmap of a canvas, an
OffscreenCanvas (its transferToImageBitmap too), a worker's OffscreenCanvas,
and what reaches a worklet's own parameter (an AudioParam); every disconnect
form answers as the engine's.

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
function paint(g){var gr=g.createLinearGradient(0,0,64,32);gr.addColorStop(0,'#f60');gr.addColorStop(1,'#069');g.fillStyle=gr;
 g.fillRect(0,0,64,32);g.fillStyle='rgba(102,204,0,0.7)';g.font='14px sans-serif';g.fillText('Cwm fjord',2,20)}
function draw(){var c=document.createElement('canvas');c.width=64;c.height=32;paint(c.getContext('2d'));return c}
async function encode(src){
  var chunks=[],err=null;var enc=new VideoEncoder({output:function(ch){var b=new Uint8Array(ch.byteLength);ch.copyTo(b);chunks.push(b)},error:function(e){err=e}});
  enc.configure({codec:'vp8',width:64,height:32,bitrate:200000,framerate:30});
  var f=new VideoFrame(src,{timestamp:0});enc.encode(f,{keyFrame:true});f.close();await enc.flush();
  if(err)return 'err '+err;var all=[];chunks.forEach(function(b){for(var i=0;i<b.length;i++)all.push(b[i])});return chunks.length?h(all):'none'}
var WORKER = h.toString()+paint.toString()+encode.toString()+
 "onmessage=async function(){try{var o=new OffscreenCanvas(64,32);paint(o.getContext('2d'));postMessage(await encode(o))}catch(e){postMessage('err '+e.name)}}";
async function worklet(param){
  var ac=new OfflineAudioContext(1,128*64,44100);
  await ac.audioWorklet.addModule(URL.createObjectURL(new Blob(["var s=[],sent=0;registerProcessor('t',class extends AudioWorkletProcessor{"+
   "static get parameterDescriptors(){return [{name:'p',defaultValue:0,automationRate:'a-rate'}]}"+
   "process(i,o,prm){var a="+(param?"prm.p":"i[0]&&i[0][0]")+";if(a&&a.length>1&&s.length<2048){for(var k=0;k<a.length;k++)s.push(a[k])}"+
   "if(!sent&&s.length>=2048){sent=1;var x=0;for(var k=0;k<s.length;k++)x+=Math.abs(s[k]);this.port.postMessage(String(x))}return true}})"],{type:'text/javascript'})));
  var n=new AudioWorkletNode(ac,'t');var got=new Promise(function(ok){n.port.onmessage=function(e){ok(e.data)}});
  var o=ac.createOscillator();o.type='triangle';o.frequency.value=10000;var cmp=ac.createDynamicsCompressor();o.connect(cmp);
  var r={};
  if(param){r.ret=(cmp.connect(n.parameters.get('p'))===undefined)}else{r.ret=(cmp.connect(n)===n)}
  if(!param){
   var sp=ac.createGain(),f=[];
   sp.connect(n);sp.disconnect(n);try{sp.disconnect(n);f.push('no')}catch(e){f.push(e.name)}
   sp.connect(n,0,0);sp.disconnect(n,0,0);try{sp.disconnect(n,0,0);f.push('no')}catch(e){f.push(e.name)}
   sp.connect(n);sp.disconnect(n,0);try{sp.disconnect(n,0);f.push('no')}catch(e){f.push(e.name)}
   try{sp.connect(n,0,5);f.push('no')}catch(e){f.push(e.name)}
   r.forms=f.join(',');
  }
  n.connect(ac.destination);o.start();await ac.startRendering();
  r.sum=await Promise.race([got,new Promise(function(ok){setTimeout(function(){ok('timeout')},3000)})]);
  return r}
async function run(){
 var r={}, c=draw();
 try{var vf=new VideoFrame(c,{timestamp:0});r.isFrame=(vf instanceof VideoFrame)&&VideoFrame.name==='VideoFrame'&&
   /\[native code\]/.test(Function.prototype.toString.call(VideoFrame))&&vf.codedWidth===64;vf.close()}catch(e){r.isFrame='err '+e.name}
 try{r.encoder=await encode(c)}catch(e){r.encoder='err '+e.name}
 try{r.bitmap=await encode(await createImageBitmap(c))}catch(e){r.bitmap='err '+e.name}
 try{var o=new OffscreenCanvas(64,32);paint(o.getContext('2d'));r.offscreen=await encode(o)}catch(e){r.offscreen='err '+e.name}
 try{var o2=new OffscreenCanvas(64,32);paint(o2.getContext('2d'));r.transfer=await encode(o2.transferToImageBitmap())}catch(e){r.transfer='err '+e.name}
 try{r.worker=await new Promise(function(ok){var w=new Worker(URL.createObjectURL(new Blob([WORKER],{type:'text/javascript'})));
   w.onmessage=function(e){ok(e.data)};w.onerror=function(){ok('error')};w.postMessage(1);setTimeout(function(){ok('timeout')},8000)})}catch(e){r.worker='err '+e.name}
 try{var a=await worklet(false);r.worklet=a.sum;r.connectReturns=a.ret;r.forms=a.forms}catch(e){r.worklet='err '+e.name}
 try{var b=await worklet(true);r.param=b.sum;r.paramReturns=b.ret}catch(e){r.param='err '+e.name}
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


VIDEO = ("encoder", "bitmap", "offscreen", "transfer", "worker")
AUDIO = ("worklet", "param")


def measured(run_ike, url):
    """Off twice (its values are the engine's own and steady: else nothing below says anything),
    then every level, Balanced twice."""
    off = session(run_ike, url, "off")
    assert session(run_ike, url, "off") == off, "Off varies between sessions: the comparison would be empty"
    got = {lv: session(run_ike, url, lv) for lv in ("balanced", "strict", "maximum")}
    got["balanced2"] = session(run_ike, url, "balanced")
    return off, got


@pytest.fixture(scope="module")
def results(request):
    return {}


def test_audio_worklet_inputs_and_parameters_get_the_noise(run_ike, site, results):
    if "r" not in results:
        results["r"] = measured(run_ike, site)
    off, got = results["r"]
    for k in AUDIO:
        assert not str(off[k]).startswith(("err", "timeout")), (k, off[k])
    assert off["forms"] == "InvalidAccessError,InvalidAccessError,InvalidAccessError,IndexSizeError", off
    for level, one in got.items():
        assert one["connectReturns"] is True and one["paramReturns"] is True, (level, one)
        assert one["forms"] == off["forms"], (level, one["forms"])        # as the engine answers
        for k in AUDIO:
            assert one[k] != off[k], (level, k, "the worklet read the real samples")
            assert abs(float(one[k]) / float(off[k]) - 1) < 0.002, (level, k, one[k])
    assert all(got["balanced2"][k] != got["balanced"][k] for k in AUDIO), "the same in two sessions"


def test_video_frames_of_a_canvas_get_the_noise(run_ike, site, results):
    if "r" not in results:
        results["r"] = measured(run_ike, site)
    off, got = results["r"]
    if not isinstance(off.get("encoder"), str) or off["encoder"].startswith(("err", "none")):
        pytest.skip("no VideoEncoder here (%s): not verified" % off.get("encoder"))
    for level, one in got.items():
        assert one["isFrame"] is True, (level, one)
        for k in VIDEO:
            assert not str(one[k]).startswith(("err", "timeout")), (level, k, one[k])
            assert one[k] != off[k], (level, k, "the encoder's chunks are the real picture's")
    assert all(got["balanced2"][k] != got["balanced"][k] for k in VIDEO), "the same in two sessions"
