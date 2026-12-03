"""Run the real local translation protocol with a test backend."""

import os
import sys
from pathlib import Path
from time import sleep

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ike.translateworker import FakeBackend, main  # noqa: E402


class ControlledBackend(FakeBackend):
    def __init__(self, args):
        super().__init__()
        self.delay = args.delay
        # Open the control file after sandbox setup and only for reading.
        self.crash_file = args.crash_file

    def translate(self, model, segments, beam):
        if self.crash_file is not None and self.crash_file.exists():
            os._exit(1)
        if self.delay:
            sleep(self.delay)
        return super().translate(model, segments, beam)


def arguments(parser):
    parser.add_argument("--delay", type=float, default=0.0)
    parser.add_argument("--crash-file", type=Path)


def control_paths(args):
    return [args.crash_file.resolve().parent] if args.crash_file is not None else ()


if __name__ == "__main__":
    main(ControlledBackend, arguments, control_paths)
