"""A file too large to be shown whole can be fixed from its excerpt at the failure (the drill, 2026-11-28).

ike/window.py (175 KB) never fits the reserves' budget of whole files; the reserves' fix of it was refused as
"not one of the files shown" every time. Since 2026-12-07 no answer is refused for the file it names (49 answers in
three days were: the owner, "elimina tutte le regole che le ostacolano a parte quelle basilari sulla sicurezza"):
AUTOMAT's rules say which files may change, and the text to replace must be found in the file."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location("exc_" + name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_a_file_is_fixed_from_its_excerpt_and_no_answer_is_refused_for_the_file_it_names(tmp_path):
    reserve, context = load("autofix-reserve"), load("autofix-context")
    (tmp_path / "ike").mkdir()
    lines = 60000                                             # larger than the whole files any provider gets
    big = "".join("x%d = %d\n" % (i, i) for i in range(lines)) + "page.recentlyAudible()\n"
    assert len(big) > reserve.FILES_BUDGET
    (tmp_path / "ike" / "window.py").write_text(big)
    (tmp_path / "ike" / "other.py").write_text("y = 1\n")
    failure = ('Traceback (most recent call last):\n  File "/srv/ike/window.py", line %d, in tab\n'
               "AttributeError: 'QWebEnginePage' object has no attribute 'recentlyAudible'\n") % (lines + 1)
    text, related = context.build(tmp_path, failure, recent=False)
    assert related[0] == "ike/window.py" and "%d  page.recentlyAudible()" % (lines + 1) in text
    assert "ike/window.py" not in reserve.files_shown(tmp_path, related)     # too large to be shown whole
    edit = {"file": "ike/window.py", "find": "%d  page.recentlyAudible()" % (lines + 1),
            "replace": "page.isRecentlyAudible()"}
    assert reserve.apply_edits(tmp_path, [edit]) == ["ike/window.py"]
    assert (tmp_path / "ike" / "window.py").read_text().endswith("page.isRecentlyAudible()\n")
    # a file of I.K.E.'s own code the failure did not name: its line was in the logs, and the fix is there
    assert reserve.apply_edits(tmp_path, [{"file": "ike/other.py", "find": "y = 1", "replace": "y = 2"}]) \
        == ["ike/other.py"]
    # what AUTOMAT's rules refuse stays refused, and so does a file that is not there or not in the repository
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("y = 1\n")
    for path, why in (("tests/test_x.py", "may not be changed"), ("ike/none.py", "not a file of the repository"),
                      ("../ike/other.py", "not a file of the repository"),
                      (str(tmp_path / "ike" / "other.py"), "not a file of the repository")):
        with pytest.raises(ValueError, match=why):
            reserve.apply_edits(tmp_path, [{"file": path, "find": "y = 1", "replace": "y = 3"}])


def test_a_line_break_written_inside_a_string_is_read_as_meant():
    # 2026-12-04, the bench: Antigravity's answer copied code across lines inside a JSON string (a real line break,
    # not "\n") and was thrown away ("Invalid control character"); it is read as the model meant it
    reserve = load("autofix-reserve")
    answer = '{\n  "edits": [{"file": "a.js", "old": "var a = 1;\n  var b = 2;", "new": "var a = 1;\tvar b = 3;"}]\n}'
    edit = reserve.parse(answer)["edits"][0]
    assert edit["old"] == "var a = 1;\n  var b = 2;" and edit["new"] == "var a = 1;\tvar b = 3;"
    # what is not JSON stays refused
    import pytest
    with pytest.raises(ValueError):
        reserve.parse('{"edits": [{"file": "a.js", "old": "x}')
