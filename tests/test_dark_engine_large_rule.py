"""The I.K.E. Dark Engine on a rule that holds a site's whole palette, read again for its pictures
(1.1.44: a technology news site, three rules of about 1,870 colour variables each, every one read
and written again each time one of the rules' pictures came back: 1.7 s of a page's load).

From 200 declarations on, a rule's variables are read in one pass from the block's own text, and a
rule read again does not write the values that are already there. Nothing else may change, so the
page is loaded with the engine as it is and with the engine made to read and write one by one as
before (the same source, its threshold out of reach), and the two must leave the same rules and
the same colours on every element:

- while the page changes the rule between one picture and the next (a variable pointed elsewhere,
  made a plain colour, given a priority, removed; a value of the engine's removed or overwritten);
- with all of that done before the first picture comes back;
- with values a reading of the text could trip over (a string with ";" and "}", an escape, braces,
  an empty value, "!important", a data: address, a gradient, channels of a colour).

The pictures are held by the test's server until the page asks for each, so the order of the steps
is the same on every computer. A third engine, which skips every value it wrote once, must leave
something else: the pages do reach the writes that are skipped. Real engine, local pages.
"""

import struct
import threading
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_security import JS


def png(grey):
    """A plain picture of one light grey: the engine makes it dark and writes it into the rule."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\x00" + bytes([grey] * 3) * 48 for _ in range(48))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 48, 48, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


REFS = 40                # variables that point at another one: written for text and border at each reading


def block(t):
    """The declarations of a palette: 320 colours, REFS variables that point at them, three
    pictures that come back one at a time, and the values that are hard to read from a text."""
    out = ["--gap:4px", "--scale:1 1 1"]
    for i in range(320):
        v = 255 - (i * 37) % 120 if i % 3 else (i * 53) % 90         # light and dark colours, mixed
        out.append("--%s%d:rgb(%d,%d,%d)%s" % (t, i, v, v, min(255, v + 6), " !important" if i % 17 == 5 else ""))
    out += ["--%sr%d:var(--%s%d%s)" % (t, i, t, i * 3, ", #fff" if i % 4 == 0 else "") for i in range(REFS)]
    out += ["--%sp%d:url(/pic/%s%d.png)" % (t, i, t, i) for i in range(3)]
    svg = "data:image/svg+xml;charset=utf8,%3Csvg xmlns='http://www.w3.org/2000/svg'%3E%3Cpath fill='%23fff' d='M0 0h9v9z'/%3E%3C/svg%3E"
    out += ['--%sstr:"a;b}c: d"' % t, "--%sempty:" % t, "--%sesc:a\\;b" % t, '--%sjson:{"a": [1, 2; 3]}' % t,
            '--%ssvg:url("%s")' % (t, svg), "--%sgrad:linear-gradient(#fff, #eee 50%%, rgb(240 240 240))" % t,
            "--%shsl:0 0%% 100%%" % t, "--%striple:250 250 250" % t,
            "--%sshadow:0 1px 2px rgba(0,0,0,.2), inset 0 0 0 1px #fff" % t,
            "background-color:var(--%sr0)" % t, "color:var(--%sr1) !important" % t]
    return ";".join(out)


def boxes(t):
    return "".join('<div class="%sbox%d" id="%sbox%d">%d</div>' % (t, i, t, i, i) for i in range(REFS))


USES = "".join(".%(t)sbox%(i)d{background-color:var(--%(t)sr%(i)d);color:var(--%(t)sr%(j)d);"
               "border:2px solid var(--%(t)sr%(k)d);height:14px}" % {"t": t, "i": i, "j": (i + 1) % REFS, "k": (i + 2) % REFS}
               for t in "ab" for i in range(REFS))

# .ta is a plain rule (made again at once, with its variables: together()); .tb has a rule nested
# in it (written value by value). Both are read again when each of their pictures comes back.
PAGE = """<!doctype html><style id="pal">body{margin:0;background:#fff;color:#111}
.ta{%s}
.tb{%s; & .nested{outline-color:#fff}}
%s
.apic{background-image:var(--ap0);height:20px}.bpic{background-image:var(--bp1);height:20px}
.agr{background:var(--agrad);height:10px}.atr{color:rgb(var(--atriple));background:hsl(var(--ahsl))}
</style><body>
<div class="ta" id="ta">%s<div class="apic" id="apic"></div><div class="agr" id="agr"></div><div class="atr" id="atr">t</div></div>
<div class="tb" id="tb">%s<div class="bpic" id="bpic"></div><span class="nested" id="nested">n</span></div>
<script>
var ORDER = "__ORDER__";
function style(t) {                       // looked up each time: the engine may have made the rule again
  var l = document.getElementById('pal').sheet.cssRules;
  for (var i = 0; i < l.length; i++) if (l[i].selectorText === '.t' + t) return l[i].style;
}
var CHANGES = [function (t, st) {
  st.setProperty('--' + t + 'r0', 'var(--' + t + '7)');                   // pointed at another colour
  st.removeProperty('--ike-fg-' + t + 'r1');                               // a value of the engine's gone
  st.setProperty('--' + t + 'r3', '#ffffff');                              // a plain colour now
  st.setProperty('--' + t + 'r5', 'var(--' + t + '15)', 'important');      // a priority
  st.removeProperty('--' + t + 'r6');
}, function (t, st) {
  st.setProperty('--' + t + '10', 'rgb(250, 250, 210)');
  st.setProperty('--' + t + 'r8', 'var(--' + t + '30, #000)');
  st.setProperty('--ike-bd-' + t + 'r9', 'rgb(1, 2, 3)');                  // a value of the engine's overwritten
  st.setProperty('--' + t + 'r12', st.getPropertyValue('--' + t + 'r12')); // written again as it was
  st.setProperty('--' + t + 'new', '#fafafa');
}, function (t, st) {
  st.setProperty('--' + t + 'r20', 'var(--' + t + '1)');
  st.removeProperty('--ike-fg-' + t + 'r21');
}];
function change(k) { ['a', 'b'].forEach(function (t) { CHANGES[k](t, style(t)); }); }
function both(name) {                     // the engine's value is in both rules
  return ['a', 'b'].every(function (t) { return style(t).getPropertyValue(name.replace('?', t)).indexOf(name.charAt(2) === 'i' ? 'var(' : 'data:') >= 0; });
}
function when(test, then) { var t = setInterval(function () { if (test()) { clearInterval(t); then(); } }, 20); }
function picture(k, then) {               // the server lets picture k go; on when the engine has written it
  fetch('/go/' + k);
  when(function () { return both('--?p' + k); }, then);
}
when(function () { return both('--ike-fg-?r2'); }, function () {          // the engine has done both rules
  if (ORDER === 'early') { change(0); change(1); change(2); }
  picture(0, function () {
    if (ORDER === 'between') change(0);
    picture(1, function () {
      if (ORDER === 'between') change(1);
      picture(2, function () { if (ORDER === 'between') change(2); window.__done = true; });
    });
  });
});
</script>""" % (block("a"), block("b"), USES, boxes("a"), boxes("b"))


@pytest.fixture
def site():
    held = [threading.Event() for _ in range(3)]

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            kind, _, rest = self.path.strip("/").partition("/")
            data, ctype = b"", "text/plain"
            if kind == "page":
                for event in held:
                    event.clear()
                data, ctype = PAGE.replace("__ORDER__", rest).encode(), "text/html; charset=utf-8"
            elif kind == "pic":
                held[int(rest[1])].wait(30)
                data, ctype = png(250), "image/png"
            elif kind == "go":
                held[int(rest)].set()
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d" % srv.server_address[1]
    srv.shutdown()


STEPS = JS + r'''
SITE = "__SITE__"
READ = r"""JSON.stringify((function () {
  var o = {rules: [], colours: {}}, l = document.getElementById('pal').sheet.cssRules, site = location.origin;
  for (var i = 0; i < l.length; i++) o.rules.push(l[i].cssText.split(site).join(''));
  Array.prototype.forEach.call(document.querySelectorAll('[id]'), function (e) {
    var c = getComputedStyle(e);
    o.colours[e.id] = [c.backgroundColor, c.color, c.borderTopColor, c.backgroundImage.split(site).join(''), c.outlineColor];
  });
  return o;
})())"""

# the engine as it is; made to read and write one by one, as before; and one that skips every
# value it wrote once, whatever the block holds now (it must be found out)
ENGINES = {
    "now": None,
    "one_by_one": ("var LARGE = 200;", "var LARGE = Infinity;"),
    "skips_all": ("return !!now && !!text && !!undo &&", "return !!text || !!now && !!undo &&"),
}

def stats(view):
    from PyQt6.QtWebEngineCore import QWebEngineScript
    box = {}
    view.page().runJavaScript("JSON.stringify(window.__ikeDEStats || null)",
                              QWebEngineScript.ScriptWorldId.ApplicationWorld, lambda r: box.setdefault("r", r))
    for _ in range(200):
        if "r" in box:
            break
        yield 20
    return json.loads(box.get("r") or "null")

def steps(ike, qapp, out):
    from ike import darkengine
    view = ike.windows[0].current_view()
    source = darkengine.source
    yield 500
    for name, swap in ENGINES.items():
        text = source()
        if swap:
            out["swapped_" + name] = text.count(swap[0])
            text = text.replace(swap[0], swap[1])
        darkengine.source = lambda text=text: text
        darkengine.install(view.page().profile())
        for order in ("between", "early"):
            yield from load(view, SITE + "/page/" + order)
            for _ in range(400):
                if (yield from js(view, "window.__done === true")):
                    break
                yield 50
            yield 300
            out[name + "_" + order] = json.loads((yield from js(view, READ)))
            out[name + "_" + order + "_stats"] = yield from stats(view)
'''


def light(css):
    r, g, b = (int(x) for x in css[css.index("(") + 1:].split(")")[0].split(",")[:3])
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255


def test_a_large_rule_read_again_for_its_pictures(run_ike, site, slower):
    out = run_ike(STEPS.replace("__SITE__", site), settings={"dark_mode": "on", "dark_engine": "ike"}, timeout=240)
    assert out["swapped_one_by_one"] == 1 and out["swapped_skips_all"] == 1, out      # each engine is the one meant
    for order in ("between", "early"):
        now, before = out["now_" + order], out["one_by_one_" + order]
        assert len(now["rules"]) > 2 * REFS and len(now["colours"]) > 2 * REFS, now
        assert now["rules"] == before["rules"], order
        assert now["colours"] == before["colours"], order
        for t in "ab":
            rule = next(r for r in now["rules"] if r.startswith(".t%s " % t))
            # the three pictures came back and were written; what the page took away or overwrote
            # of the engine's is there again, the engine's own value
            assert all("--%sp%d: url(\"data:" % (t, k) in rule for k in range(3)), (order, t)
            assert "--ike-fg-%sr1:" % t in rule and "rgb(1, 2, 3)" not in rule, (order, t)
            bg, fg = now["colours"]["t" + t][:2]
            assert light(bg) < 0.3 and light(fg) > 0.6, (order, t, bg, fg)
        assert out["now_%s_stats" % order].get("bulk", 0) >= 1, out["now_%s_stats" % order]
    # the writes that are skipped are reached: skipping them all leaves other rules
    assert out["skips_all_between"]["rules"] != out["now_between"]["rules"]
    assert out["skips_all_early"]["rules"] != out["now_early"]["rules"]
    # and the reason for it: the engine's own time (two rules of 370 variables, read four times each)
    slower("two rules of 370 variables, ms against one by one", out["now_between_stats"]["ms"],
           out["one_by_one_between_stats"]["ms"])
