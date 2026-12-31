"""Headless Solara UI smoke test.

Renders the real Solara ``Page`` component with reacton (the engine Solara uses),
clicks the real Solara buttons and reads the rendered grid back.  This is NOT a
real browser, but it does exercise the actual UI component tree, button handlers,
reactive state and the periodic ticker thread.

Run:  python ui_smoke_test.py
"""
from __future__ import annotations

import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):          # arrows/symbols on Windows consoles
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ipyvuetify as v  # noqa: E402
import reacton  # noqa: E402

import app  # noqa: E402

passed = 0


def check(cond, label):
    global passed
    if not cond:
        raise AssertionError(f"FAILED: {label}")
    passed += 1
    print(f"  PASS  {label}")


def walk(w):
    yield w
    for c in getattr(w, "children", ()) or ():
        if not isinstance(c, str):
            yield from walk(c)


class UI:
    def __init__(self):
        self.box, self.rc = reacton.render(app.Page(), handle_error=False)

    def click(self, label):
        self.rc.find(v.Btn, children=[label]).widgets[0].click()

    def grid(self):
        for w in walk(self.box):
            st = getattr(w, "style_", "") or ""
            if "display:grid" in st:
                return w
        raise RuntimeError("grid not found")

    def cells(self):
        return list(self.grid().children)

    def size(self):
        n = len(self.cells())
        return int(round(n ** 0.5))

    def find_cell(self, marker):
        """Return (x,y) of first cell whose style contains marker."""
        cells, n = self.cells(), self.size()
        for i, c in enumerate(cells):
            if marker in c.style_:
                return (i % n, n - 1 - i // n)
        return None

    def count(self, marker):
        return sum(1 for c in self.cells() if marker in c.style_)

    def texts(self):
        return [t for w in walk(self.box) for t in (getattr(w, "children", ()) or ()) if isinstance(t, str)]

    def has_text(self, s):
        return any(s in t for t in self.texts())

    def wait(self, cond, timeout=30.0):
        end = time.time() + timeout
        while time.time() < end:
            if cond():
                return True
            time.sleep(0.05)
        return False

    def close(self):
        self.rc.close()


ROBOT = "border:2px solid #9ec5ff"
PATH = "background:#ffd400"
RETURN = "background:#b6ff00"
CLOSED = "background:#5bb8ea"


def main():
    print("== SOLARA UI SMOKE TEST (headless reacton render, not a browser) ==")
    ui = UI()
    try:
        check(ui.has_text("ROBOT RESCUE MISSION"), "title rendered")
        check(ui.size() == 15, "Level 1 grid is 15x15 (225 Solara cells)")
        check(ui.find_cell(ROBOT) == (1, 1), "robot visible at (1,1)")

        # ---- manual pad: real Solara buttons -------------------------------
        for label, expect in (("→", (2, 1)), ("↑", (2, 2)), ("↓", (2, 1)), ("←", (1, 1))):
            ui.click(label)
            check(ui.wait(lambda e=expect: ui.find_cell(ROBOT) == e, 3), f"click {label}: robot on the visible grid -> {expect}")
        ui.click("←"); ui.click("←")
        check(ui.wait(lambda: ui.has_text("outside the grid"), 3), "blocked move shows status message")
        check(ui.find_cell(ROBOT) == (0, 1), "robot stays at (0,1) after a blocked move")

        # ---- level selection --------------------------------------------------
        ui.click("HARD")
        check(ui.wait(lambda: ui.size() == 20, 3), "HARD -> 20x20 grid (Level 7)")
        ui.click("Level 9")
        check(ui.wait(lambda: ui.has_text("GROUND ZERO"), 3), "Level 9 selected")
        ui.click("EASY")
        check(ui.wait(lambda: ui.size() == 15, 3), "EASY -> 15x15 grid (Level 1)")
        check(ui.find_cell(ROBOT) == (1, 1), "level switch reset the robot position")

        # ---- AI autonomous: the acceptance scenario ------------------------------
        ui.click("AI AUTONOMOUS")
        ui.click("FAST")
        check(ui.wait(lambda: ui.has_text("Mode: AI AUTONOMOUS"), 3), "AI AUTONOMOUS selected")
        ui.click("START MISSION")
        check(ui.wait(lambda: ui.has_text("RUNNING") or ui.has_text("RESCUING"), 3), "status RUNNING / RESCUING")
        check(ui.wait(lambda: ui.count(CLOSED) > 0, 10), "A* search (explored cells) visible on the grid")
        check(ui.wait(lambda: ui.count(PATH) > 1, 10), "yellow A* path to the human visible on the grid")
        check(ui.has_text("RESCUE HUMAN #") or ui.wait(lambda: ui.has_text("RESCUE HUMAN #"), 3), "objective: RESCUE HUMAN #n")
        p0 = ui.find_cell(ROBOT)
        check(ui.wait(lambda: ui.find_cell(ROBOT) != p0, 5), "robot moves on the grid")
        check(ui.wait(lambda: any(t.startswith("RETURN TO SAFE ZONE") for t in ui.texts()), 30), "objective switched to RETURN TO SAFE ZONE")
        check(ui.wait(lambda: ui.count(RETURN) > 0, 10), "lime A* return path visible on the grid")
        check(ui.wait(lambda: ui.has_text("1 / 3"), 30), "rescued counter reached 1 / 3")

        ui.click("PAUSE")
        check(ui.wait(lambda: ui.has_text("PAUSED"), 3), "PAUSE -> PAUSED overlay")
        pos = ui.find_cell(ROBOT)
        time.sleep(0.6)
        check(ui.find_cell(ROBOT) == pos, "robot frozen while paused")
        ui.click("RESUME")
        check(ui.wait(lambda: ui.find_cell(ROBOT) != pos or ui.has_text("LEVEL COMPLETE"), 10), "RESUME: robot moves again")

        check(ui.wait(lambda: ui.has_text("LEVEL COMPLETE"), 60), "LEVEL COMPLETE screen after all 3 humans delivered")
        check(ui.has_text("3 / 3"), "rescued counter 3 / 3")
        ui.click("NEXT LEVEL ▶")
        check(ui.wait(lambda: ui.has_text("DEBRIS FIELD"), 3), "NEXT LEVEL loads Level 2")
        ui.click("RESET")
        check(ui.wait(lambda: ui.has_text("RESET: level reloaded"), 3), "RESET works")
        check(ui.find_cell(ROBOT) == (1, 1) and ui.count(CLOSED) == 0 and ui.count(PATH) == 0, "RESET cleared robot, search and path")
    finally:
        ui.close()
    print(f"\nALL {passed} UI SMOKE CHECKS PASSED  [Solara component tree tested headlessly - NOT a real browser]")


if __name__ == "__main__":
    main()
