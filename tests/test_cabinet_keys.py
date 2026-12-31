"""Send real KEYDOWN events through both cabinet launch paths."""
import os
import sys
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
import play
from play import pg
from screen import Screen
from drive import FONT

source = sys.argv[1]
for debug in (False, True):
    seen = []
    FONT.clear()  # Each call to main shuts down pygame fonts.
    events = iter([[], [pg.event.Event(pg.KEYDOWN, key=pg.K_F10)],
                   [pg.event.Event(pg.KEYDOWN, key=pg.K_F10)],
                   [pg.event.Event(pg.KEYDOWN, key=pg.K_F12)],
                   [pg.event.Event(pg.KEYDOWN, key=pg.K_F10)],
                   [pg.event.Event(pg.KEYDOWN, key=pg.K_F12)],
                   [pg.event.Event(pg.KEYDOWN, key=pg.K_RETURN, mod=pg.KMOD_ALT)],
                   [pg.event.Event(pg.QUIT)]])

    def present(display, study=False):
        seen.append((display.debug, display.fullscreen, study))

    args = ["play.py", "--mute", "--rom", source] + (["--debug"] if debug else [])
    with patch.object(sys, "argv", args), patch.object(pg.event, "get", lambda: next(events)), \
         patch.object(Screen, "present", present):
        play.main()
    assert seen == [
        (debug, False, False),  # launch
        (debug, True, False),   # F10
        (debug, False, False),  # F10
        (debug, False, debug),  # F12 opens rescue only in debug
        (debug, True, debug),   # F10 preserves the current view
        (debug, True, False),   # F12
        (debug, False, False),  # Alt+Enter
    ], seen
print("F10 and Alt+Enter preserve both launcher layouts. F12 is debug only.")
