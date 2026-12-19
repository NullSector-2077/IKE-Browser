# Cyber QML and AUTOMAT

What AUTOMAT's maintenance needs to know about Cyber QML, and the adaptations agreed with the
AUTOMAT conversation (none of AUTOMAT's rules is changed by this work).

## New files and where AUTOMAT meets them

- `ike/qmltabs.py` (Python, read by every code check like the rest of `ike/`).
- `ike/qml/*.qml`: I.K.E.'s own QML, shipped with `ike/` (the PKGBUILD copies `ike/` whole; the
  self-update payload carries it like the other resources). They call the bridge's slots by name,
  so `tests/test_code_order.py` reads them among the callers (a slot named only in QML is not
  dead code) and knows Qt Quick's own names.
- `ike/resources/icons/sets/cyber/*.svg`: own icons, under `OWN_RESOURCE_DIRS` like the other sets.
- `tests/test_cyber_qml.py`: icon rules and coverage, the strip in a real run (offscreen, Qt
  Quick's software path), the classic default loading no Qt Quick module, the way back to the
  classic interface, the theme's colour of lines.

## The dependency

PyQt6's `QtQml`, `QtQuick` and `QtQuickWidgets` need Arch's `qt6-declarative`. It is already
installed wherever `qt6-webengine` is (its own dependency); it is now used directly, so
`tools/inventory.py` rightly asks for it to be declared. Agreed with the AUTOMAT conversation
(2026-12-19), in one commit of its own: the PKGBUILD's depends, `QtQuickWidgets` in
`tools/inventory.py`'s `QT_MODULE_PACKAGES`, `qt6-declarative` among `tools/check-components.py`'s
followed `ARCH_PACKAGES`, and in `tests/test_components.py` among the packages brought by another
(qt6-webengine brings it, so `arch.yml` is not touched) with its version in the test's `ARCH_NOW`.
No baseline file is added. pip's `PyQt6` (the test requirements) already
contains these modules: nothing new to install on GitHub's machines.

## Qt and PyQt6 updates

A new Qt or PyQt6 is tested as today; Cyber QML adds tests that run in every category that runs
`tests/test_cyber_qml.py`. A failure there when Cyber QML is off by default never reaches a user
who did not choose it, but it is a failure all the same (a wrong result or a crash), never a
speed or memory question.

## What is never touched

The protection levels, AdBlock (and YouTube's), anti-fingerprinting, the Dark Engine, the
sandbox, passwords, site isolation, the signing and update channel, AUTOMAT's workflows and rules.
