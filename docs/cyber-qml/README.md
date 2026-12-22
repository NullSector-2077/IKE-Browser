# Cyber QML (experimental)

An experimental interface for I.K.E. drawn with Qt Quick (QML), beside the classic Qt Widgets one.
In I.K.E. since 1.2.3 (pull request #573, merged on 2026-12-21; its branch
`experiment/cyber-qml-interface` is gone); it is off by default and nothing changes for whoever does
not turn it on.

- Where: Settings → Appearance, its last rows → Interface: **Classic** (default) or **Cyber QML
  (experimental, after a restart)**, and, with Cyber QML chosen, **Tab shape** (Facet, Line, Chip).
- What it draws today: the tabs (across the top, down the side, icons only). Everything else is the
  classic interface; see [ARCHITECTURE.md](ARCHITECTURE.md) for what is converted and why.
- The way back: if a run with Cyber QML does not close normally, the next start uses the classic
  interface by itself and says so once; if Qt Quick is missing, or a window's strip cannot be made,
  the classic tabs are used at once and the choice is kept.
- Its icons: [I.K.E. Cyber Icons](ICONS.md), a set usable in both interfaces.
- Its colours: any theme; the ready-made **Cyber graphite** (dark grey, cyber azure lines) was made
  for it, and its colours, the colour of the icons' lines included, can be changed like any theme's.

Documents:

- [ANALYSIS.md](ANALYSIS.md): what was tried before (1.1.0, 1.1.2, 1.1.48) and what this does not repeat.
- [ARCHITECTURE.md](ARCHITECTURE.md): how the QML strip sits in the window, one tab logic, the bridge,
  the fall-back, memory and graphics.
- [ICONS.md](ICONS.md): the drawing rules of I.K.E. Cyber Icons.
- [AUTOMAT-NOTES.md](AUTOMAT-NOTES.md): what AUTOMAT needs to know, and the adaptations to agree on.
- [REVIEW.md](REVIEW.md): the review dossier (tests, measures, limits, risks).
