#!/usr/bin/env python3
"""When an attempt of AUTOMAT is going in circles (no AI here; tools/autofix-reserve.py --tried).

**Going in circles** (Loop): the fingerprint of each patch (tools/automat-memory.py patch_hash) is compared with
the ones this attempt already made and with the ones that failed before for this error. A patch that already
failed is told to the model once; the same patch twice is an answer not kept, undone, and the next model is
asked (never the attempt stopped: its other models may find another way).
"""


class Loop:
    """The patches of one attempt, by fingerprint. check(): "" for a new patch, "tried" for one that
    already failed for this error before (the model is told once), "twice" for the same patch a second
    time in this attempt or again after being told: not kept, the next model goes on."""

    def __init__(self, tried=()):
        self.tried = {t for t in tried if t}
        self.seen = {}

    def check(self, fingerprint):
        if not fingerprint:
            return ""
        self.seen[fingerprint] = self.seen.get(fingerprint, 0) + 1
        if self.seen[fingerprint] >= 2:
            return "twice"
        if fingerprint in self.tried:
            return "tried"
        return ""
