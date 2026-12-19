# What was tried before

The history read before writing a line (CHANGELOG.md, ROADMAP.md, the code of 1.1.x).

## Tab shapes in Qt Widgets

- **1.1.0**: the theme "I.K.E. Cyber" brought three tab shapes painted on the classic `QTabBar`
  (style sheets and a proxy style).
- **1.1.2**: the theme and its shapes were removed by the owner's choice: they were drawn over a
  `QTabBar` that lays its tabs out as rectangles, so close buttons, the drag picture, the elided
  title and the hover area kept the rectangle while the drawing did not.
- **1.1.48**: "The tabs keep their shape: Qt cannot draw other shapes well." The address field got
  its octagonal cut corners instead, and Cyber Effects moved to GPU sheets (`ike/cardlight.py`,
  `ike/cybereffects.py`).

What this does not repeat: no shape is painted over a widget that lays out rectangles. In Qt Quick
the shape *is* the item (Qt Quick Shapes, `CurveRenderer`): its hit area, its close mark, the
drag and the fold all follow the drawing.

## Other parts read

- Themes (`ike/themes.py`): six ready-made themes, user themes from five colours, art per bar
  (`ike/themeart.py`); the theme editor (`ike/dialogs.py`). Cyber QML takes the palette as it is,
  so every theme, user and picture themes included, works with it.
- Icon sets (`ike/icons.py`): I.K.E.'s glyphs, Lucide, Phosphor, Phosphor Bold, Breeze; drawn in
  the palette's colour at paint time. I.K.E. Cyber Icons joins them; none is removed.
- The octagonal address bar and the shield stay as they are: the strip's octagon-cut plates (chip
  shape, the new-tab plate, the close mark) use the same 45-degree language.
- Cyber Effects: `play()` draws on the window's GPU sheet over an anchor widget and a rectangle;
  with Cyber QML the anchor is the strip and the rectangle the QML tab's (`TabStrip.tab_rect`).
  Power saving, effects off and reduced motion are read the same way (`polish.moving`,
  `effects.on`, `effects.duration`).
- Repaints, black backgrounds, OpenGL and fractional scaling: Qt WebEngine in Qt 6 already draws
  through Qt Quick's scene graph (its view is a `QQuickWidget`), so the window is already composited
  by Qt's RHI. A `QQuickWidget` strip adds no new kind of graphics context; a native child window
  (`createWindowContainer`) would, with the stacking and transparency problems seen before, so it
  was not used.
- AUTOMAT's rules (CLAUDE.md, AGENTS.md, docs/MAINTENANCE.md): see AUTOMAT-NOTES.md.
