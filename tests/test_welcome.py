"""The welcome of the first start (welcome.WelcomeDialog): its four steps and what it keeps.

Each step shows its count, its question and its one choice (the language, the
level with one plain line each, the search engine, the default browser never
ticked by itself); Back is hidden on the first step and Next says Done on the
last. Skip keeps everything as it was; Done keeps only what changed, applies
the protection again only when the level changed, and asks for the default
browser only when the switch was ticked. 1.2.0: written before the dialog's
constructor was split into named steps.
"""

STEPS = r'''
from PyQt6.QtWidgets import QComboBox, QLabel, QRadioButton


def page(dlg, i):
    """What a step's page holds, in its order: the kind of each widget and its text or choices."""
    out = []
    lay = dlg.pages.widget(i).layout()
    for n in range(lay.count()):
        w = lay.itemAt(n).widget()
        if w is None:
            out.append("stretch")
        elif isinstance(w, QComboBox):
            out.append(["choice", [w.itemText(k) for k in range(w.count())], w.currentText()])
        elif isinstance(w, QRadioButton):
            out.append(["level", w.text(), w.isChecked()])
        elif isinstance(w, QLabel):
            out.append(["line", w.text(), w.buddy() is not None])
        else:
            out.append([type(w).__name__, w.text(), w.isChecked()])
    return out


def shown(dlg):
    return [dlg.count.text(), dlg.question.text(), dlg.back.isVisibleTo(dlg), dlg.next.text(),
            dlg.pages.currentIndex()]


def steps(ike, qapp, out):
    from ike import handoff, welcome
    asked = []
    handoff.set_default_browser = lambda: asked.append("default")
    applied = []
    ike.shields.apply_settings = lambda: applied.append("applied")
    cfg = ike.config
    cfg["shield_level"] = "maximum"              # not one of the welcome's three: Balanced is chosen
    cfg.save()
    before = dict(cfg.data)
    dlg = welcome.WelcomeDialog(ike)
    out["title"] = [dlg.windowTitle(), dlg.head.text(), dlg.later.text(), dlg.skip.text(), dlg.back.text()]
    out["pages"] = [page(dlg, i) for i in range(dlg.pages.count())]
    out["walk"] = [shown(dlg)]
    for _ in range(4):                            # Next three times, then once more on the last step
        if dlg.step < 3:
            dlg.next.click()
        out["walk"].append(shown(dlg))
    dlg.back.click()
    out["walk"].append(shown(dlg))
    dlg.go(9)
    out["walk"].append(shown(dlg))
    dlg.go(-3)
    out["walk"].append(shown(dlg))
    dlg.level_rows["strict"][0].setChecked(True)
    dlg.engine.setCurrentIndex(dlg.engine.count() - 1)
    dlg.default.setChecked(True)
    dlg.skip.click()
    out["skipped"] = [dlg.result(), dlg.chosen, dict(cfg.data) == before, list(asked), list(applied)]

    dlg = welcome.WelcomeDialog(ike)
    out["default_unticked"] = dlg.default.isChecked()
    dlg.go(3)
    dlg.next.click()                              # Done, nothing touched
    out["done_unchanged"] = [dlg.result(), dlg.chosen, cfg["shield_level"], list(asked), list(applied),
                             cfg["default_engine"] == before["default_engine"]]

    dlg = welcome.WelcomeDialog(ike)
    dlg.level_rows["strict"][0].setChecked(True)
    dlg.engine.setCurrentIndex(dlg.engine.count() - 1)
    dlg.default.setChecked(True)
    dlg.go(3)
    dlg.next.click()
    out["done_changed"] = [dlg.result(), dlg.chosen, cfg["shield_level"], list(asked), list(applied),
                           cfg["default_engine"] == dlg.engine.itemText(dlg.engine.count() - 1)]

    dlg = welcome.WelcomeDialog(ike)
    out["level_kept"] = dlg.chosen_level()
    dlg.go(3)
    dlg.next.click()                              # Done with the same level: nothing applied again
    out["done_same_level"] = [dlg.result(), cfg["shield_level"], list(applied)]
    yield 50
'''


def test_the_welcome_shows_its_four_steps_and_keeps_only_what_was_chosen(run_ike):
    res = run_ike(STEPS)
    assert res["title"] == ["Welcome to I.K.E.", "Welcome to I.K.E.",
                            "You can change all of this later in Settings.", "Skip", "Back"]
    language, levels, engines, default = res["pages"]
    assert language[0][0] == "choice" and language[0][1][0] == "English" and language[0][2] == "English"
    assert "Italiano" in language[0][1] and language[1] == "stretch"     # every language I.K.E. brings
    assert levels == [["level", "Compatibility", False],
                      ["line", "Blocks ads and trackers. For sites that do not work otherwise.", True],
                      ["level", "Balanced", True],
                      ["line", "Also stops sites from recognising you. Best for most people.", True],
                      ["level", "Kontrol", False],
                      ["line", "Blocks even more. A few sites may not work well.", True], "stretch"]
    assert engines[0][0] == "choice" and len(engines[0][1]) > 1 and engines[1] == "stretch"
    assert default == [["Switch", "Make I.K.E. the default browser", False], "stretch"]
    first = ["Step 1 of 4", "Which language should I.K.E. use?", False, "Next", 0]
    last = ["Step 4 of 4", "Should links from other programs open in I.K.E.?", True, "Done", 3]
    assert res["walk"] == [first,
                           ["Step 2 of 4", "How much should I.K.E. block?", True, "Next", 1],
                           ["Step 3 of 4", "Which search engine should I.K.E. use?", True, "Next", 2],
                           last, last,
                           ["Step 3 of 4", "Which search engine should I.K.E. use?", True, "Next", 2],
                           last, first]
    assert res["skipped"] == [0, False, True, [], []]
    assert res["default_unticked"] is False
    assert res["done_unchanged"] == [1, True, "balanced", [], ["applied"], True]   # Maximum is not one of its three
    assert res["done_changed"] == [1, True, "strict", ["default"], ["applied", "applied"], True]
    assert res["level_kept"] == "strict"
    assert res["done_same_level"] == [1, "strict", ["applied", "applied"]]


REFUSED = r'''
import os
from pathlib import Path


def steps(ike, qapp, out):
    from ike import welcome
    warned = []
    welcome.QMessageBox.warning = lambda parent, title, text: warned.append(text)
    main = Path(os.environ["XDG_CONFIG_HOME"]) / "mimeapps.list"
    out["after"] = []
    for damage in ("not utf-8", "a folder"):
        main.parent.mkdir(parents=True, exist_ok=True)
        if damage == "a folder":
            main.unlink()
            main.mkdir()
        else:
            main.write_bytes(b"[Default Applications]\nx=\xff\xfe\n")
        dlg = welcome.WelcomeDialog(ike)
        dlg.default.setChecked(True)
        dlg.go(3)
        dlg.next.click()
        out["after"].append([damage, dlg.result(), dlg.chosen, len(warned)])
    out["warned"] = warned[:1]
    yield 50
'''


def test_a_default_browser_that_cannot_be_written_is_told_and_the_welcome_ends(run_ike):
    """The list of default apps cannot be read (not UTF-8) or written (a folder in its
    place): the welcome says so and ends as usual, with what was chosen kept."""
    res = run_ike(REFUSED)
    assert res["after"] == [["not utf-8", 1, True, 1], ["a folder", 1, True, 2]]
    assert res["warned"] == ["Could not change the default browser. "
                             "Set it in System Settings → Default Applications."]
