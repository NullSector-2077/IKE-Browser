# Prepared CHANGELOG lines for 1.1.37

CHANGELOG.md's first section must be the version in `ike/__init__.py`
(tests/test_versions.py, tools/automerge.py), so these lines go into it when
1.1.37 is prepared; each pull request of the programme says which are its own.

### Safer tab suspension and a private cache for each site (the evolution programme after 1.1.36)

From the owner's programme of 2026-11-30 (compare I.K.E. with the other
browsers and close the real gaps); the study, the measurements and what was
left are in docs/review/evolution-1.1.37/. No protection is weaker, no
feature removed; 1.1.36's optimisations are untouched.

- **Every site has its own HTTP cache.** Measured: a tracker's file cached
  under one site was served from the cache under another site, at every
  protection level, so it could keep an identifier there. Chrome, Firefox and
  Brave keep the cache apart for each site; Qt WebEngine leaves it off (Chrome
  turns it on from its servers). I.K.E. now turns it on in the engine, with
  the cache of compiled scripts, as it did for the connections in 1.1.30. A
  site's own pages still share their cache.
- **A suspended tab no longer loses what was typed in it.** After its idle
  time (60 minutes, unchanged) a background tab was unloaded even with a
  message half written in an editor (as in web mail: the text was gone when
  the tab came back) or while a sign-in window it opened was still waiting
  for it. Now the tab is suspended only where the web engine agrees, and not
  while text the user typed is still in it, or while a window it opened (or
  that opened it) can still answer. Tabs opened with the middle button are
  suspended as before. A page that only a frozen state suits (a PDF) is left
  running until it is shown again.
- **Memory pressure is read from the kernel.** As before, tabs left alone
  longest are suspended early when less than a tenth of the memory is
  available; now also when less than a fifth is available and the kernel
  says programs are really waiting for memory (with zram, as on CachyOS,
  free memory alone says little). A tab whose page process serves no other
  tab goes first: it gives its whole process back.
- **Arch packages and other installers ask first, like programs.** A file
  downloaded from a site on the protection lists or never visited before
  asks before it is saved when it is a program or a script; the list now
  also has what Arch, Flatpak, Snap and KDE install (`.pkg.tar.zst` and the
  other Arch packages, which `pacman -U` installs with an install script run
  as root; Flatpak bundles and references; Snaps; KWin scripts and Plasma
  widgets), other shells', Perl and Ruby scripts, and the Windows programs
  Wine opens.

- **The toolbar keeps its buttons when the window grows narrow at once.**
  The room left of the address bar, made to centre it in a wide window,
  stayed when the window became much narrower in one step (tiled to a
  corner, un-maximized, moved to a smaller screen): the toolbar was then
  wider than the window, and Qt hid the address bar, the last buttons and
  the menu under its own arrow until the window grew again. The room now
  gives way at once; a button appearing beside the address bar (Translate,
  "Install in I.K.E.") or the window buttons coming back also measure the
  toolbar again.
