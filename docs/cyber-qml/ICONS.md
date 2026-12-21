# I.K.E. Cyber Icons

I.K.E.'s own set (`ike/resources/icons/sets/cyber/`, key `cyber`, "I.K.E. Cyber Icons"), chosen in
Settings → Appearance → Icons, in the classic interface and in Cyber QML alike. Own work, under
I.K.E.'s licence (GPL-3.0-or-later); no font, no service, nothing downloaded. The SVG files are
the source: edit them by hand, keeping the rules below (tests/test_cyber_qml.py checks them).

## Drawing rules

- Grid 24 × 24, live area 3–21; one stroke, 1.5, `currentColor`; caps cut flat (`butt`), joins
  round. No fill except small solid marks (dots, the picture-in-picture plate, a marked
  bookmark), always `currentColor`. Only `<path>` elements (an optional `rotate()`); no text,
  style, gradient, filter, glow, opacity or link.
- Circles are true circles; curves are soft. Corners are round unless one is meant:
  - **the signature**: a frame's top-right corner is cut at 45 degrees and the cut is set apart
    from the frame by a short gap (windows, documents, the lock, the bookmark, the shield's
    shoulder, a tab's right shoulder);
  - **rings open at the same place**: the round instruments (information, question, globe, the
    magnifier, the gear's hub) have a short opening at the top right;
  - **points stay points**: an arrow's tip (`stroke-linejoin="miter"` on that path only), the
    gear's teeth, the full-screen corners.
- No glow and no colour of their own: states (hover, pressed, disabled, active) are the interface's.
  A theme may give the icons a colour of lines (`lines`, e.g. Cyber graphite's azure); the
  theme editor offers it as "Icon lines". Without it they are drawn in the text colour, and so are
  they with the desktop's icon theme, whose own icons cannot take it (one colour for every icon).
- Readable at 16, 18, 20, 24 and 32 px on light, dark and high-contrast themes.

## Coverage

Every icon name the interface asks for comes from the set when it is chosen (79 icons; tested by
opening every window, menu and Settings page in a real run and reading `icons.seen`:
`tests/test_icons.py`). A new icon name in the
interface needs its Cyber drawing in the same change.
