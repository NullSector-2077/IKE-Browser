"""Study (not a test of the suite): on real sites, with nobody typing, how many
tabs does I.K.E.'s "typed text" check (ike/tabmemory.py) keep from being
suspended? Each site is shown, left, and its frames asked (EDITS_JS); a
diagnostic copy names the first field that counted.

Run from the repository inside the Arch chroot (network and NSS set up):
  cp docs/review/evolution-1.1.37/scripts/memory/study_edits_realsites.py tests/_study_edits.py
  python -m pytest -q -s -p no:cacheprovider tests/_study_edits.py; rm tests/_study_edits.py
Prints one JSON line per site (STUDY ...) and a summary."""
import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # the repository, once copied into tests/
SITES = [ln.split() for ln in (ROOT / "docs/review/evolution-1.1.37/scripts/memory/sites.txt")
         .read_text().splitlines() if ln.strip()]
if os.environ.get("STUDY_ONLY"):          # a few sites only: a comma-separated list of substrings
    SITES = [s for s in SITES if any(k in s[1] for k in os.environ["STUDY_ONLY"].split(","))]

# the first version's rule (1.1.37 draft: every kind of field), to name what it counted
DIAG_JS = r"""(function () {
  var d = document, a = d.activeElement;
  while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement;
  if (d.designMode === 'on') return 'designMode';
  if (a && a.isContentEditable && /\S/.test(a.textContent || '')) return 'editable:' + a.tagName;
  var els = d.querySelectorAll('input, textarea, select');
  for (var i = 0; i < els.length && i < 3000; i++) {
    var e = els[i], t = (e.type || '').toLowerCase(), id = e.tagName + '#' + (e.id || e.name || '') + '[' + t + ']';
    if (e.tagName === 'SELECT') {
      var def = -1, o = e.options;
      if (e.multiple) { for (var j = 0; j < o.length; j++) if (o[j].selected !== o[j].defaultSelected) return 'select-multi:' + id; }
      else { for (var k = 0; k < o.length; k++) if (o[k].defaultSelected) def = k;
             if (o.length && e.selectedIndex !== (def < 0 ? 0 : def)) return 'select:' + id; }
    } else if (t === 'checkbox' || t === 'radio') { if (e.checked !== e.defaultChecked) return 'check:' + id; }
    else if (t === 'file') { if (e.files && e.files.length) return 'file:' + id; }
    else if (t !== 'hidden' && t !== 'submit' && t !== 'button' && t !== 'reset' && t !== 'image') {
      if (e.value !== e.defaultValue) return 'value:' + id + '=' + String(e.value).slice(0, 30);
    }
  }
  return '';
})()"""


def test_study(run_ike, tmp_path):
    home = tmp_path / "home"
    nss = Path(os.environ.get("HOME", "/home/tester")) / ".pki/nssdb"
    if nss.exists():
        shutil.copytree(nss, home / ".pki/nssdb")
    sites = json.dumps([u for _k, u in SITES])
    out = run_ike("""
        import json, time
        from ike import tabmemory
        DIAG = %(diag)r
        def steps(ike, qapp, out):
            yield 300
            win = ike.windows[0]
            rows = []
            for url in json.loads(%(sites)r):
                v = win.add_tab(url)
                yield 7000
                blank = win.add_tab("about:blank")
                yield 1500
                p = getattr(v, "edits", None)
                diag = {}
                fr = tabmemory._frames(v.page())
                for i, f in enumerate(fr):
                    f.runJavaScript(DIAG, tabmemory._WORLD_ID, lambda r, i=i: diag.setdefault(i, r))
                for _ in range(100):
                    if len(diag) >= len(fr):
                        break
                    yield 20
                why = [(fr[i].url().toString()[:60], r) for i, r in sorted(diag.items()) if r]
                rows.append({"url": url, "frames": len(fr), "edited": bool(p and p["edited"]),
                             "pending": p["left"] if p else None, "why": why})
                print("STUDY", json.dumps(rows[-1]), flush=True)
                for t in (v, blank):
                    if t in win.views:
                        win.close_tab(t)
                yield 300
            out["rows"] = rows
    """ % {"diag": DIAG_JS, "sites": sites}, timeout=1500)
    rows = out["rows"]
    for r in rows:
        print("STUDY", json.dumps(r))
    print("STUDY-SUMMARY", json.dumps({"sites": len(rows), "kept": sum(r["edited"] for r in rows),
                                       "pending": sum(bool(r["pending"]) for r in rows)}))
