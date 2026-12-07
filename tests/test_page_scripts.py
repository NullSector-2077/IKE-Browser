"""The page scripts and engine settings every profile gets from Shields.apply_settings.

Each choice that adds, drops or shapes one of I.K.E.'s own scripts (the protection's
script with its settings, the cookie notices', the passwords', the desktop's media
controls', automatic scrolling, the backdrop) is changed in turn and the profile's
scripts are read in their order, with their world, injection point and frames; the
engine settings the same call gives (the languages asked of sites, WebRTC) too, and a
private window's profile. 1.2.0: written before apply_settings was split into named steps.
"""

STEPS = r'''
import json

from PyQt6.QtWebEngineCore import QWebEngineSettings

OWN = ("content", "content-2", "ike-consent", "ike-pw", "ike-autoscroll", "ike-backdrop")


def fp_settings(src):
    """The settings the protection's script was given (its __IKE_CFG__)."""
    i = src.index('{"level"')
    return json.JSONDecoder().raw_decode(src, i)[0]


def own(p):
    out = []
    for s in p.scripts().toList():
        if s.name() in OWN:
            out.append([s.name(), s.worldId(), s.injectionPoint().name, s.runsOnSubFrames()])
    return out


def look(ike, p):
    fp = [s for s in p.scripts().toList() if s.name() == "content"]
    cfg = fp_settings(fp[0].sourceCode()) if fp else None
    return {"own": own(p), "names": [s.name() for s in p.scripts().toList()].count("content"),
            "fp": cfg and {k: cfg[k] for k in ("level", "gpc", "nofp", "ffua", "sites", "wkout")},
            "consent": [json.loads(s.sourceCode()[s.sourceCode().index('{"off"'):].split("}")[0] + "}")
                        for s in p.scripts().toList() if s.name() == "ike-consent"],
            "media sites": [('["music.example"]' in s.sourceCode()) for s in p.scripts().toList()
                            if s.name() == "content-2"],
            "language": p.httpAcceptLanguage(),
            "webrtc": p.settings().testAttribute(QWebEngineSettings.WebAttribute.WebRTCPublicInterfacesOnly)}


def steps_asked(ike, p):
    """The steps one more call asks for, in their order, each still done."""
    from ike import spelling, tabmemory
    calls, sh = [], ike.shields

    def wrap(holder, name, label):
        real = getattr(holder, name)

        def rec(*a, **k):
            calls.append(label)
            return real(*a, **k)
        setattr(holder, name, rec)
        return lambda: setattr(holder, name, real) if isinstance(holder, type(spelling)) else delattr(holder, name)
    undo = [wrap(sh, n, n) for n in ("_chrome_fonts", "_identity", "_autoclean_script", "_drop_site_scripts",
                                     "_video_scripts")]
    undo += [wrap(spelling, "apply", "spelling.apply"), wrap(tabmemory, "install", "tabmemory.install"),
             wrap(sh.user_scripts, "apply", "user_scripts.apply")]
    sh.workers_out = lambda: ["w.example"]
    sh.apply_settings(p)
    wkout = fp_settings([s for s in p.scripts().toList() if s.name() == "content"][0].sourceCode())["wkout"]
    del sh.workers_out
    for u in undo:
        u()
    return [calls, wkout]


def steps(ike, qapp, out):
    from ike import ikeextensions
    yield 800
    cfg = ike.config
    p = ike.windows[0].current_view().page().profile()
    key = {e: ikeextensions.BY_ID[e].key for e in ("passwords", "autoscroll", "plasma")}

    def turn(name, **changes):
        for k, v in changes.items():
            cfg[key.get(k, k)] = v
        ike.shields.apply_settings()
        out[name] = look(ike, p)

    turn("start")
    turn("autoscroll", autoscroll=True)
    turn("no passwords", passwords=False)
    turn("media", plasma=True, di_media=True, media_sites=["Music.example.", ""])
    turn("no media", plasma=False)
    turn("no consent", comp_consent=False, plasma=True)
    turn("consent", comp_consent=True, site_levels={"a.example": "off", "b.example": "strict"},
         site_opts={"c.example": {"consent": False, "fp": False}, "d.example": {"fp": True},
                    "e.example": {"consent": True}})
    turn("strict", shield_level="strict", login_compat=True, send_gpc=True, webrtc_hide_ip=False,
         accept_language="de-DE,de")
    turn("no login", login_compat=False, send_gpc=False)
    turn("off", shield_level="off", login_compat=True, send_gpc=True)
    turn("again", shield_level="balanced", webrtc_hide_ip=True)
    out["calls"] = steps_asked(ike, p)
    private = ike.new_window(private=True)
    yield 800
    pp = private.current_view().page().profile()
    ike.shields.apply_settings(pp)
    out["private"] = look(ike, pp)
    out["profiles"] = len(ike.shields.profiles)
'''


MEDIA, FP, BACKDROP = ["content-2", 0, "DocumentCreation", True], ["content", 0, "DocumentCreation", True], \
    ["ike-backdrop", 1, "DocumentCreation", False]
PW, SCROLL = ["ike-pw", 1, "DocumentReady", False], ["ike-autoscroll", 1, "DocumentReady", True]
CONSENT = ["ike-consent", 1, "DocumentReady", True]
LOGIN = {"appleid.apple.com": "compatibility", "idmsa.apple.com": "compatibility",
         "login.live.com": "compatibility", "login.microsoftonline.com": "compatibility"}
PAYMENTS = {"checkout.stripe.com": "off", "paypal.com": "off", "www.paypal.com": "off"}
CHOSEN = {"a.example": "off", "b.example": "strict"}


def test_each_choice_gives_the_profile_its_scripts_and_settings(run_ike):
    out = run_ike(STEPS)
    order = {"start": [MEDIA, PW, BACKDROP, FP, CONSENT],
             "autoscroll": [MEDIA, SCROLL, PW, BACKDROP, FP, CONSENT],
             "no passwords": [MEDIA, SCROLL, BACKDROP, FP, CONSENT],
             "media": [MEDIA, SCROLL, BACKDROP, FP, CONSENT],
             "no media": [SCROLL, BACKDROP, FP, CONSENT],
             "no consent": [MEDIA, SCROLL, BACKDROP, FP],
             "consent": [MEDIA, SCROLL, BACKDROP, FP, CONSENT],
             "strict": [MEDIA, SCROLL, BACKDROP, FP, CONSENT],
             "no login": [MEDIA, SCROLL, BACKDROP, FP, CONSENT],
             "off": [MEDIA, SCROLL, BACKDROP, FP],              # no cookie notices' script at Off
             "again": [MEDIA, SCROLL, BACKDROP, FP, CONSENT],
             "private": [SCROLL, BACKDROP, FP, CONSENT]}         # no desktop media controls there
    for name, scripts in order.items():
        assert out[name]["own"] == scripts, name
        assert out[name]["names"] == 1, name                     # each one once, never twice
    assert out["media"]["media sites"] == [True] and out["start"]["media sites"] == [False]
    fp = {k: out[k]["fp"] for k in order}
    assert fp["start"]["sites"] == {**LOGIN, **PAYMENTS} and fp["start"]["level"] == "balanced"
    assert fp["start"]["nofp"] == [] and fp["start"]["gpc"] is True and fp["start"]["ffua"].startswith("Mozilla/5.0")
    assert fp["consent"]["sites"] == {**CHOSEN, **LOGIN, **PAYMENTS} and fp["consent"]["nofp"] == ["c.example"]
    assert fp["strict"]["level"] == "strict"
    assert fp["no login"]["sites"] == {**CHOSEN, **PAYMENTS}
    assert fp["no login"]["gpc"] is False and fp["no login"]["ffua"] == ""
    assert fp["off"]["level"] == "off" and fp["off"]["sites"] == CHOSEN   # Off: the sign-in and payment sites too
    assert fp["again"] == fp["consent"] and fp["private"] == fp["consent"]
    off = ["www.paypal.com", "paypal.com", "checkout.stripe.com"]
    assert out["start"]["consent"] == [{"off": off}]
    assert out["consent"]["consent"] == [{"off": ["a.example", "c.example"] + off}]
    assert [out[k]["language"] for k in ("start", "strict", "again")] == \
        ["en-US,en;q=0.9", "de-DE,de;q=0.9", "de-DE,de;q=0.9"]
    assert [out[k]["webrtc"] for k in ("start", "strict", "again")] == [True, False, True]
    assert out["profiles"] == 2
    assert out["calls"] == [["_chrome_fonts", "spelling.apply", "_identity", "_autoclean_script",
                             "_drop_site_scripts", "_video_scripts", "tabmemory.install", "user_scripts.apply"],
                            ["w.example"]]
