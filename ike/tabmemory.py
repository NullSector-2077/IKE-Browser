"""I.K.E. Memory Engine: which background tab may be suspended, and which
first when the computer runs short of memory (1.1.37).

Qt WebEngine carries Chromium's own rules for discarding a tab
(``QWebEnginePage.recommendedState``, Qt's ``determineRecommendedState``,
read in the source of qt6-webengine 6.140.0):

- Active (never touch it): the tab is shown, still loading, recently audible,
  related to another open page, inspected by the developer tools, capturing
  the camera, the microphone or the screen, or its renderer crashed;
- Frozen (it may stop running, but must not be unloaded): a form was used,
  or it shows a PDF;
- Discarded: it may be unloaded; it reloads when it is shown again.

Qt itself does not enforce them: ``setLifecycleState(Discarded)`` unloads a
hidden page (it refuses only while the developer tools are open), and from
Active the advice is at most Frozen (the form and PDF rules are read only
once the page is frozen). Before 1.1.37 I.K.E. unloaded a background tab
after its idle time with only two checks (sound, loading). Now a tab is
frozen first and the advice read again; when the page must not be unloaded
it is set running again (it sees the engine's freeze and resume events).

Three things were measured on qt6-webengine 6.140.0 (tests/test_tab_memory.py,
docs/review/evolution-1.1.37/REPORT.md, 4.2):

- The engine's form rule never fires (its form-interaction helper is not fed
  in Qt). The engine restores, after a reload, text typed in a page's own
  fields, but not in an editor (``contenteditable``, as in web mail) or in a
  field a script made: that text was lost. So typed text is I.K.E.'s own
  check. A small listener in I.K.E.'s own world (unseen by the page) notes
  the fields and editors the user really typed in; when the user leaves the
  tab, its frames are asked once whether one of them still holds text that
  is not the page's own (also an editor in focus, or a visible text field
  changed before the listener was there). Boxes, lists and sliders are left
  out: scripts set them on many pages (counted, they kept 10 of 57 real sites
  alive with nobody typing; with the rule kept, none). A hidden tab cannot
  be typed in, so the answer holds until the user comes back to it; a tab
  never shown has none.
- "Related" is wider in Qt than in Chrome: a tab opened with the middle
  button shares its opener's group (Qt's ``OpenURLFromTab`` starts it in the
  opener's site instance), so the engine kept both the page and every tab
  opened from it running for ever. Only a relation a page can still use
  counts for I.K.E.: a tab whose page has ``window.opener`` (a sign-in or
  payment window waiting to answer), and the tab that opened it. For a tab
  I.K.E. knows to be related, the engine's "Active" then stands only for a
  capture (the site was allowed the camera or the microphone, or the user
  shared a screen from it) or a PDF (its address); otherwise it is unloaded.
- A tab the engine wants only frozen (a form, a PDF) is left running until
  the user shows it again, instead of being frozen and woken at every check.

When memory runs short, the tabs left alone longest go first, as before, but
a tab whose page process serves no other open tab comes before one that
shares its process: unloading the first gives its whole process back, the
second only its own page until the other tabs of its process go too.
Shortage is the kernel's own view: less than a tenth of the memory available
(as before), or less than a fifth while the kernel reports that programs are
really waiting for memory (pressure stall information,
``/proc/pressure/memory``; on CachyOS's zram the available memory alone says
too little).
"""

import time

from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineScript

_LS = QWebEnginePage.LifecycleState
_DISCARDED = getattr(_LS, "Evicted", None) or getattr(_LS, "Discarded", None)

# pressure stall information: share of the last 10 s in which at least one
# task waited for memory (the kernel's "some avg10"), in per cent
PSI_SOME_AVG10 = 10.0
LOW_FRACTION = 10            # MemAvailable < MemTotal / 10: short of memory (unchanged)
TIGHT_FRACTION = 5           # MemAvailable < MemTotal / 5: short only with real waits (PSI)

_WORLD_ID = int(QWebEngineScript.ScriptWorldId.ApplicationWorld.value)    # unseen by the page
TYPED_SCRIPT = "ike-typed"
FRAMES_MAX = 64
PROBE_STALE_S = 30           # an answer still missing after this: ask again
# In every document, in I.K.E.'s own world: the fields and editors the user
# really typed in (inside shadow roots too), at most 32. It listens to what
# only a person does there (keys, pasting, dropping, an input method's text),
# not to "input": pages and their tests send many "input" events of their own,
# and a listener of them cost 1.6 µs per event even when it returned at once
# (measured, docs/review/evolution-1.1.37/REPORT.md, 4.2).
TYPED_JS = r"""(function () {
  if (window.__ikeTyped) return;
  var typed = window.__ikeTyped = [];
  function note(e) {
    if (!e.isTrusted) return;
    var t = e.composedPath ? e.composedPath()[0] : e.target;
    if (!t || t.nodeType !== 1 || typed.indexOf(t) >= 0) return;
    typed.push(t);
    if (typed.length > 32) typed.shift();
  }
  addEventListener('keydown', note, true);
  addEventListener('paste', note, true);
  addEventListener('drop', note, true);
  addEventListener('compositionend', note, true);
})();"""
# Read only. 1: text typed and still there; 2: the page has an opener; any
# error counts as typed (the tab is then kept).
EDITS_JS = r"""(function () {
  var out = 0;
  try { if (window.opener) out = 2; } catch (x) { out = 2; }
  try {
    var d = document;
    if (d.designMode === 'on') return out | 1;
    var typed = window.__ikeTyped || [];
    for (var i = 0; i < typed.length; i++) {
      var t = typed[i];
      if (!t.isConnected) continue;
      if (t.isContentEditable) { if (/\S/.test(t.textContent || '')) return out | 1; }
      else if (t.value && t.value !== t.defaultValue) return out | 1;
    }
    var a = d.activeElement;
    while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement;
    if (a && a.isContentEditable && /\S/.test(a.textContent || '')) return out | 1;
    var TEXT = /^(|text|search|email|url|tel|password|number)$/;
    var els = d.querySelectorAll('input, textarea');
    for (var j = 0; j < els.length && j < 3000; j++) {
      var e = els[j];
      if (e.tagName === 'INPUT' && !TEXT.test(e.type || '')) continue;
      if (e.value && e.value !== e.defaultValue && e.getClientRects().length) return out | 1;
    }
    return out;
  } catch (x) { return out | 1; }
})()"""
_CAPTURE = ("MediaAudioCapture", "MediaVideoCapture", "MediaAudioVideoCapture")


def install(profile):
    """The typed-text listener in every document of a profile (each time the
    profile's scripts are set up; an older copy is replaced)."""
    scripts = profile.scripts()
    for old in scripts.find(TYPED_SCRIPT):
        scripts.remove(old)
    s = QWebEngineScript()
    s.setName(TYPED_SCRIPT)
    s.setSourceCode(TYPED_JS)
    s.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
    s.setWorldId(QWebEngineScript.ScriptWorldId.ApplicationWorld)
    s.setRunsOnSubFrames(True)
    scripts.insert(s)


def shown(view):
    """The tab is shown: it may be typed in, and a page kept because the
    engine wanted it only frozen is judged again after it is left."""
    view.seen = True
    view.keep_awake = False


def opened(view, by):
    """``view`` was opened by the page of ``by`` (a link, a pop-up)."""
    if view is None or by is None or view is by:
        return
    view.opened_by = by
    kids = getattr(by, "opened", None)
    if kids is None:
        import weakref
        kids = by.opened = weakref.WeakSet()
    kids.add(view)


def _frames(page):
    out, todo = [], [page.mainFrame()]
    while todo and len(out) < FRAMES_MAX:
        f = todo.pop(0)
        if f.isValid():
            out.append(f)
            todo.extend(f.children())
    return out


def note_left(view):
    """The user left this tab (or it is about to be suspended and was never
    asked): ask its frames whether text was typed there, and its page
    whether it has an opener. The answer arrives later in ``view.edits``."""
    try:
        frames = _frames(view.page())
    except RuntimeError:
        return
    probe = {"t": time.time(), "left": len(frames), "edited": False, "opener": None}
    view.edits = probe

    def got(result, main, probe=probe):
        if not isinstance(result, int) or result & 1:
            probe["edited"] = True          # typed, or no answer that says "nothing"
        if main:
            probe["opener"] = not isinstance(result, int) or bool(result & 2)
        probe["left"] -= 1
    for i, f in enumerate(frames):
        try:
            f.runJavaScript(EDITS_JS, _WORLD_ID, lambda r, main=(i == 0): got(r, main))
        except RuntimeError:
            got(None, i == 0)


def fresh(view):
    """True when the tab's last answer is newer than its last use."""
    probe = getattr(view, "edits", None)
    return probe is not None and probe["t"] >= (getattr(view, "last_active", 0) or 0) - 1


def _answer(view, ask=True):
    """The tab's complete, current answer, or None (asked now when ``ask``;
    never of a frozen page, which cannot answer: its question was asked
    before it was frozen)."""
    probe = getattr(view, "edits", None)
    if probe is not None and fresh(view) and probe["left"] <= 0:
        return probe
    stale = probe is None or not fresh(view) or time.time() - probe["t"] > PROBE_STALE_S
    if ask and stale:
        try:
            frozen = view.page().lifecycleState() != _LS.Active
        except RuntimeError:
            frozen = True
        if not frozen:
            note_left(view)
    return None


def unsaved(view):
    """True: the tab holds text the user typed (or that is not known
    yet: it is asked now, and the next check knows). A tab never shown (opened
    in the background, or waiting since a restored session) has none."""
    if not getattr(view, "seen", False):
        return False
    probe = _answer(view)
    return probe is None or probe["edited"]


def _alive(view):
    try:
        return not getattr(view, "sleeping", False) and view.page() is not None
    except RuntimeError:
        return False


def linked(view):
    """True when a relation the pages can still use ties this tab to another
    open one (or that is not known yet: it is asked now): its page has an
    opener, or a tab it opened has it as opener."""
    if getattr(view, "opened_by", None) is not None and _alive(view.opened_by):
        probe = _answer(view)
        if probe is None or probe["opener"] is not False:
            return True
    for kid in list(getattr(view, "opened", ()) or ()):
        if _alive(kid):
            probe = _answer(kid)
            if probe is None or probe["opener"] is not False:
                return True
    return False


def related(view):
    """True when I.K.E. knows another open tab opened this one, or was opened
    by it (the engine then calls the page "related" and wants it running)."""
    by = getattr(view, "opened_by", None)
    return (by is not None and _alive(by)) or any(_alive(k) for k in list(getattr(view, "opened", ()) or ()))


def capturing(view):
    """True when the page may be using the camera, the microphone or the
    screen: its site was allowed one of them, or a screen was shared from it."""
    page = view.page()
    if getattr(page, "_ike_screen_shared", False):
        return True
    try:
        from PyQt6.QtCore import QUrl
        from PyQt6.QtWebEngineCore import QWebEnginePermission as P
        url = view.url()
        origin = QUrl(url.scheme() + "://" + url.authority())
        for name in _CAPTURE:
            kind = getattr(P.PermissionType, name, None)
            if kind is not None and page.profile().queryPermission(origin, kind).state() == P.State.Granted:
                return True
    except Exception:
        return True
    return False


def _pdf(view):
    try:
        return view.url().path().lower().endswith(".pdf")
    except RuntimeError:
        return True


def _meminfo(path):
    info = {}
    with open(path, encoding="ascii") as f:
        for line in f:
            key, _, rest = line.partition(":")
            if key in ("MemTotal", "MemAvailable"):
                info[key] = int(rest.split()[0])
    return info


def psi_some_avg10(path="/proc/pressure/memory"):
    """The kernel's memory pressure (per cent of the last 10 s with a task
    waiting for memory), or None where the kernel does not report it."""
    try:
        with open(path, encoding="ascii") as f:
            for line in f:
                if line.startswith("some "):
                    for part in line.split()[1:]:
                        k, _, v = part.partition("=")
                        if k == "avg10":
                            return float(v)
    except (OSError, ValueError):
        pass
    return None


def memory_short(meminfo="/proc/meminfo", pressure="/proc/pressure/memory"):
    """True when the computer is short of memory: less than a tenth still
    available, or less than a fifth while tasks really wait for memory."""
    try:
        info = _meminfo(meminfo)
        avail, total = info["MemAvailable"], info["MemTotal"]
    except (OSError, ValueError, KeyError, IndexError):
        return False
    if avail < total / LOW_FRACTION:
        return True
    if avail < total / TIGHT_FRACTION:
        psi = psi_some_avg10(pressure)
        return psi is not None and psi >= PSI_SOME_AVG10
    return False


def discard(view):
    """Unload a hidden tab's page if the engine and I.K.E.'s own checks agree;
    True when it was.

    The caller has checked what only the window knows (the tab shown, the split
    view, a tab still waiting for its first load). A page that must not be
    unloaded is left as it was (running, or frozen if it already was)."""
    froze = False
    try:
        page = view.page()
        audible = getattr(page, "isRecentlyAudible", getattr(page, "recentlyAudible", lambda: False))()
        if getattr(view, "keep_awake", False) or audible:
            return False
        if unsaved(view) or linked(view):
            return False
        before = page.lifecycleState()
        if before == _DISCARDED:
            return False
        if before == _LS.Active:
            page.setLifecycleState(_LS.Frozen)
            if page.lifecycleState() != _LS.Frozen:
                return False            # Qt refused (developer tools)
            froze = True
        advice = page.recommendedState()
        if advice == _LS.Active and related(view) and not capturing(view) and not _pdf(view):
            advice = _DISCARDED         # only Qt's wide "related": no usable link (linked() above)
        if advice != _DISCARDED:
            if advice == _LS.Frozen:
                view.keep_awake = True  # a form or a PDF: not asked again until it is shown
            return False
        page.setLifecycleState(_DISCARDED)
        if page.lifecycleState() == _DISCARDED:
            froze = False
            view.frozen = False
            return True
        return False
    except Exception:                   # the page went away meanwhile (as before 1.1.37)
        return False
    finally:
        if froze:
            try:
                view.page().setLifecycleState(_LS.Active)
            except Exception:
                pass


def pressure_order(candidates, alive, pid_of):
    """The idle tabs to suspend under memory pressure, best first.

    ``candidates``: (last_active, window, view) of tabs idle long enough;
    ``alive``: every live (not suspended) tab, to know which page processes
    are shared. A tab that frees a whole process comes before one that shares
    it; within each group, the one left alone longest first."""
    users = {}
    for v in alive:
        pid = pid_of(v)
        if pid:
            users[pid] = users.get(pid, 0) + 1

    def key(item):
        last, _w, v = item
        pid = pid_of(v)
        return (not (pid and users.get(pid, 0) == 1), last)
    return sorted(candidates, key=key)
