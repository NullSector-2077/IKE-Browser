"""What a panel shows, read the way a user meets it, for the tests of the toolbar's panels.

PARTS is code for a test's steps (the browser runs it, next to test_security.JS):
parts(layout) gives each row of a panel in its order, a row of several widgets
as a list, a card with its own rows inside it; each widget is its kind with its
text and its name for a screen reader, its object name where it has one, and
"hidden" where it is hidden.
"""

PARTS = r'''
from PyQt6.QtWidgets import QAbstractButton, QComboBox, QFrame, QLabel, QProgressBar, QPushButton, QSlider


def part(w):
    """A widget of the panel as the user meets it: its kind, its text, what names it for a screen reader."""
    if isinstance(w, QSlider):
        out = ["slider", w.minimum(), w.maximum(), w.singleStep(), w.pageStep(), w.accessibleName()]
    elif isinstance(w, QComboBox):
        out = ["choice", w.accessibleName(), [w.itemText(i) for i in range(min(3, w.count()))]]
    elif isinstance(w, QProgressBar):
        out = ["progress", w.isTextVisible(), w.accessibleName()]
    elif isinstance(w, QLabel):
        buddy = w.buddy()
        out = ["label", w.text(), buddy is not None and (buddy.accessibleName() or type(buddy).__name__)]
        if w.pixmap() is not None and not w.pixmap().isNull():
            out.append("picture")
    elif isinstance(w, QAbstractButton):
        out = [type(w).__name__, w.text(), w.toolTip(), w.accessibleName()]
        if isinstance(w, QPushButton) and w.isDefault():
            out.append("default")
    elif isinstance(w, QFrame) and w.frameShape() == QFrame.Shape.HLine:
        out = ["line"]
    elif w.layout() is not None:
        out = ["card", parts(w.layout())]
    else:
        out = [type(w).__name__]
    if w.objectName():
        out.append(w.objectName())
    if w.isHidden():
        out.append("hidden")
    return out if len(out) > 1 else out[0]


def parts(lay):
    out = []
    for i in range(lay.count()):
        it = lay.itemAt(i)
        if it.widget() is not None:
            out.append(part(it.widget()))
        elif it.layout() is not None:
            out.append(parts(it.layout()))
    return out
'''
