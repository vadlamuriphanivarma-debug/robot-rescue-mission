"""Verifies the MANUAL PILOT controls (logic level, no browser needed).

Run:  python control_test.py
"""
from __future__ import annotations

import os
import sys

if hasattr(sys.stdout, "reconfigure"):          # arrows/symbols on Windows consoles
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from game.game_controller import (MODE_AI, MODE_MANUAL, GameController,  # noqa: E402
                                  MissionState)

UP, DOWN, LEFT, RIGHT = (0, 1), (0, -1), (-1, 0), (1, 0)
passed = 0


def check(cond: bool, label: str) -> None:
    global passed
    if not cond:
        raise AssertionError(f"FAILED: {label}")
    passed += 1
    print(f"  PASS  {label}")


def walk(ctrl: GameController, path) -> None:
    """Drive the robot along a list of cells using ONLY manual_move (button clicks)."""
    for a, b in zip(path, path[1:]):
        assert ctrl.manual_move(b[0] - a[0], b[1] - a[1]), f"move {a}->{b} refused: {ctrl.message}"


def main() -> None:
    print("== MANUAL CONTROL TEST ==")
    c = GameController(1, MODE_MANUAL)
    start = c.model.robot.pos
    check(start == (1, 1), f"Level 1 robot starts at (1,1): {start}")
    check(c.state == MissionState.READY, "state is READY before the first move")

    # --- the four buttons -------------------------------------------------
    check(c.manual_move(*RIGHT) and c.model.robot.pos == (2, 1), "RIGHT: (1,1) -> (2,1)")
    check(c.state in (MissionState.RESCUING, MissionState.RUNNING), "first move starts the mission")
    check(c.manual_move(*UP) and c.model.robot.pos == (2, 2), "UP: (2,1) -> (2,2)")
    check(c.manual_move(*DOWN) and c.model.robot.pos == (2, 1), "DOWN: (2,2) -> (2,1)")
    check(c.manual_move(*LEFT) and c.model.robot.pos == (1, 1), "LEFT: (2,1) -> (1,1)")
    check(c.snapshot().robot_pos == (1, 1), "UI snapshot shows the new robot position")
    check(c.model.grid.get_cell_list_contents([(1, 1)]).count(c.model.robot) == 1,
          "Mesa grid really contains the robot at (1,1)")
    check(c.moves == 4, "4 successful moves counted")

    # --- boundary ---------------------------------------------------------
    score_before = c.score.score
    c.manual_move(*LEFT)
    check(c.model.robot.pos == (0, 1), "moves to the left border (0,1)")
    check(not c.manual_move(*LEFT), "LEFT outside the grid is refused")
    check(c.model.robot.pos == (0, 1) and "outside" in c.message.lower(), f"robot stays, message: '{c.message}'")
    check(c.score.score <= score_before, "invalid move gives no points")
    check(c.invalid_moves == 1, "invalid move counted")

    # --- obstacle ---------------------------------------------------------
    c = GameController(1, MODE_MANUAL)
    model = c.model
    adj = None
    for cell in model.obstacles:
        for d in (UP, DOWN, LEFT, RIGHT):
            n = (cell[0] - d[0], cell[1] - d[1])      # robot cell from which d enters obstacle
            if model.is_walkable(n) and c.planner.plan(model.robot.pos, n).found:
                adj = (n, d, cell)
                break
        if adj:
            break
    check(adj is not None, "found a free cell next to an obstacle")
    cell, d, obst = adj
    walk(c, c.planner.plan(model.robot.pos, cell).path)
    check(model.robot.pos == cell, f"robot walked (manually) next to obstacle {obst}")
    c.score.score = 50
    check(not c.manual_move(*d), "moving INTO the obstacle is refused")
    check(model.robot.pos == cell, "robot did not move")
    check("blocked by obstacle" in c.message.lower(), f"status message: '{c.message}'")
    check(c.score.score == 45, "small penalty applied (-5)")

    # --- pause / mode / finished states ----------------------------------
    c.pause_game()
    check(not c.manual_move(*UP) and c.state == MissionState.PAUSED, "no movement while PAUSED")
    c.resume_game()
    check(c.state in (MissionState.RESCUING, MissionState.RUNNING), "resume restores play")
    c.set_mode(MODE_AI)
    pos = model.robot.pos
    check(not c.manual_move(*UP) and model.robot.pos == pos, "pad is inactive in AI mode")
    c.set_mode(MODE_MANUAL)

    # --- complete a whole mission with button clicks only ------------------
    c = GameController(1, MODE_MANUAL)
    for _ in range(c.model.victims.__len__()):
        victim = c.model.waiting_victims()[0]
        walk(c, c.planner.plan(c.model.robot.pos, victim.pos).path)
        check(c.model.robot.carrying is victim, f"manual pickup of HUMAN #{victim.vid}")
        walk(c, c.planner.plan(c.model.robot.pos, c.model.safe_cells).path)
        check(victim.status == "DELIVERED", f"manual delivery of HUMAN #{victim.vid}")
    check(c.state == MissionState.COMPLETED, "manual mission COMPLETED")
    check(c.snapshot().rescued == 3, "rescued counter 3 / 3")
    check(not c.manual_move(*UP), "no movement after completion")

    print(f"\nALL {passed} CONTROL CHECKS PASSED  [LOGIC TESTED - manual movement changes the Mesa position]")


if __name__ == "__main__":
    main()
