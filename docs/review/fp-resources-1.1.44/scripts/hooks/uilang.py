"""I.K.E.'s interface in the language of this run (the "language" setting), as pictures: every
page of the Settings, the menus of the menu bar, the window on I.K.E.'s own error page and on
the new tab page (whose greeting and clock change with the time: for the eye, not for a
comparison). The result holds a digest of each picture's pixels; the pictures themselves go
to OUT.shots/ when SHOTS=1."""
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c


def steps(ike, qapp, out):
    from PyQt6.QtGui import QImage

    from ike import i18n
    from ike.dialogs import SettingsDialog
    shots = os.environ["IKE_TEST_OUT"] + ".shots"
    keep = os.environ.get("SHOTS") == "1"
    if keep:
        os.makedirs(shots, exist_ok=True)

    def picture(name, widget):
        image = widget.grab().toImage().convertToFormat(QImage.Format.Format_RGB32)
        out["pictures"][name] = hashlib.sha1(image.constBits().asstring(image.sizeInBytes())).hexdigest()[:16]
        if keep:
            image.save("%s/%s.png" % (shots, name))

    win = ike.windows[0]
    win.resize(1280, 800)
    yield 2500
    out["language"] = i18n.current()
    out["pictures"] = {}
    view = win.current_view()
    picture("newtab", win)
    yield from c.load(view, "http://127.0.0.1:9/", 1200)         # nothing listens there: I.K.E.'s error page
    picture("error", win)
    for key, menu in list(win.menubar_menus.items()) + [("burger", win.burger)]:
        menu.aboutToShow.emit()
        menu.ensurePolished()
        menu.adjustSize()
        picture("menu-" + key, menu)
    dialog = ike.show_settings(win)
    yield 600
    for page in SettingsDialog.PAGES:
        dialog.show_page(page)
        yield 350
        picture("settings-" + page, dialog)
    dialog.close()
