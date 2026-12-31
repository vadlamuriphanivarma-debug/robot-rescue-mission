"""Full logic self-test of ROBOT RESCUE MISSION (no browser needed).

Run:  python self_test.py
"""
from __future__ import annotations

import os
import sys
from collections import deque

if hasattr(sys.stdout, "reconfigure"):          # arrows/symbols on Windows consoles
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ai.astar import astar, manhattan  # noqa: E402
from game.game_controller import (ACTIVE_STATES, MODE_AI, MODE_MANUAL,  # noqa: E402
                                  GameController, MissionState)
from game.levels import SPECS, all_levels, get_level, validate_level  # noqa: E402
from model.rescue_model import RescueModel  # noqa: E402

passed = 0


def check(cond: bool, label: str) -> None:
    global passed
    if not cond:
        raise AssertionError(f"FAILED: {label}")
    passed += 1
    print(f"  PASS  {label}")


def bfs_cost(start, goals, w, h, blocked):
    goals = set(goals)
    seen = {start: 0}
    q = deque([start])
    while q:
        cur = q.popleft()
        if cur in goals:
            return seen[cur]
        for dx, dy in ((0, 1), (0, -1), (-1, 0), (1, 0)):
            n = (cur[0] + dx, cur[1] + dy)
            if 0 <= n[0] < w and 0 <= n[1] < h and n not in blocked and n not in seen:
                seen[n] = seen[cur] + 1
                q.append(n)
    return None


def run_ai(ctrl: GameController, dt: float = 0.05, max_ticks: int = 20000) -> int:
    n = 0
    while ctrl.state in ACTIVE_STATES and n < max_ticks:
        ctrl.tick(dt)
        n += 1
    return n


# ------------------------------------------------------------------ sections
def test_levels() -> None:
    print("\n[1] LEVELS")
    levels = all_levels()
    check(len(levels) == 9, "9 levels exist")
    expected = {1: (15, 3, 120), 2: (15, 3, 120), 3: (15, 3, 120),
                4: (20, 4, 100), 5: (20, 4, 100), 6: (20, 4, 100),
                7: (20, 5, 75), 8: (20, 5, 75), 9: (20, 5, 75)}
    for lv in levels:
        size, humans, secs = expected[lv.number]
        check((lv.width, lv.height, lv.human_count, lv.time_limit) == (size, size, humans, secs),
              f"Level {lv.number} ({lv.difficulty}) {size}x{size}, {humans} humans, {secs}s")
        problems = validate_level(lv)
        check(problems == [], f"Level {lv.number} loads & is solvable ({lv.name})")
        model = RescueModel(lv)
        check(model.robot.pos == lv.robot_start and lv.robot_start not in lv.obstacles,
              f"Level {lv.number} robot position valid {lv.robot_start}")
        check(all(h.pos not in lv.obstacles and model.in_bounds(h.pos) for h in model.victims),
              f"Level {lv.number} human positions valid")
        check(all(c not in lv.obstacles for c in lv.safe_cells) and lv.robot_start in lv.safe_cells,
              f"Level {lv.number} safe zone valid ({len(lv.safe_cells)} cells)")
        cells = [lv.robot_start, *lv.humans]
        check(len(cells) == len(set(cells)), f"Level {lv.number} no duplicate critical objects")
        blocked = set(lv.obstacles)
        for i, hpos in enumerate(lv.humans, 1):
            r1 = astar(lv.robot_start, hpos, lv.width, lv.height, blocked.__contains__)
            r2 = astar(hpos, list(lv.safe_cells), lv.width, lv.height, blocked.__contains__)
            check(r1.found and r2.found, f"Level {lv.number} A*: robot->human {i} ({r1.path_length}) and human->safe ({r2.path_length})")
    counts = [len(lv.obstacles) for lv in levels]
    check(counts == sorted(counts) and len(set(counts)) == 9, f"obstacle count rises with level: {counts}")
    check(len({tuple(sorted(lv.obstacles)) for lv in levels}) == 9, "all 9 maps are different")
    check(len({lv.humans for lv in levels}) == 9, "all 9 human layouts are different")
    try:
        get_level(10)
        check(False, "invalid level raises")
    except ValueError:
        check(True, "invalid level 10 is rejected (ValueError)")


def test_astar() -> None:
    print("\n[2] A* PATHFINDING")
    n_checked = 0
    for lv in all_levels():
        blocked = set(lv.obstacles)
        for hpos in lv.humans:
            res = astar(lv.robot_start, hpos, lv.width, lv.height, blocked.__contains__)
            assert res.found
            n_checked += 1
            assert res.path[0] == lv.robot_start and res.path[-1] == hpos
            assert all(c not in blocked for c in res.path), "path crosses obstacle"
            assert all(manhattan(a, b) == 1 for a, b in zip(res.path, res.path[1:])), "diagonal/jump"
            assert res.cost == len(res.path) - 1 == res.path_length
            assert res.cost == bfs_cost(lv.robot_start, [hpos], lv.width, lv.height, blocked), "not optimal"
            assert res.nodes_explored == len(res.closed_order) == len(set(res.closed_order))
            assert res.cost >= manhattan(lv.robot_start, hpos)
    check(n_checked == sum(l.human_count for l in all_levels()),
          f"{n_checked} routes: respect obstacles, 4-connected, cost == moves == BFS optimum")
    # unreachable goal
    walls = {(1, 0), (1, 1), (1, 2)}
    res = astar((0, 0), (2, 0), 3, 3, walls.__contains__)
    check(not res.found and res.path == [], f"unreachable goal -> no path ({res.reason})")
    check(not astar((0, 0), (0, 0), 3, 3, {(0, 0)}.__contains__).found, "blocked start -> no path")
    check(not astar((0, 0), (5, 5), 3, 3, lambda c: False).found, "goal outside grid -> no path")
    r = astar((0, 0), (0, 0), 3, 3, lambda c: False)
    check(r.found and r.path == [(0, 0)] and r.cost == 0, "start == goal -> empty move list")
    r = astar((0, 0), [(2, 0), (0, 1)], 3, 3, lambda c: False)
    check(r.found and r.goal == (0, 1), "multi-goal A* picks the nearest goal")
    evs = r.events
    check(any(e.kind == "open" for e in evs) and any(e.kind == "close" for e in evs),
          "search events (OPEN/CLOSED) are recorded")


def test_ai_acceptance_level1() -> None:
    print("\n[3] ACCEPTANCE SCENARIO - LEVEL 1, AI AUTONOMOUS")
    c = GameController(1, MODE_MANUAL)
    c.set_mode(MODE_AI)
    check(c.mode == MODE_AI and c.state == MissionState.READY, "AI AUTONOMOUS selected, READY")
    s0 = c.snapshot()
    check(len(s0.humans) == 3 and s0.humans[0][0] == 1, f"Human #1 exists at {s0.humans[0][1]} (and #2, #3)")
    check(c.start_game() and c.state in ACTIVE_STATES, "START MISSION -> mission running")

    trace: list[str] = []
    seen_closed = False
    seen_final_path = False
    positions = [c.model.robot.pos]
    last_obj = None
    first_target = None
    first_stats = None
    return_stats = None
    picked_at = None
    delivered_events = 0
    prev_rescued = 0
    for _ in range(20000):
        if c.state not in ACTIVE_STATES:
            break
        c.tick(0.03)
        s = c.snapshot()
        if s.objective != last_obj:
            trace.append(s.objective)
            last_obj = s.objective
        if first_target is None and s.target_id:
            first_target = s.target_id
        if s.astar_status == "SEARCHING" and s.closed:
            seen_closed = True
        if s.path and s.path_kind == "rescue" and first_stats is None and s.astar_status == "FOLLOWING PATH":
            seen_final_path = True
            first_stats = (s.path_length, s.nodes_explored, s.path_cost)
            # displayed stats must equal the real A* run
            plan = c.plan
            check(s.path_length == len(plan.path) - 1 == plan.cost, f"PATH LENGTH shown ({s.path_length}) == real A* path moves")
            check(s.nodes_explored == plan.nodes_explored == len(plan.closed_order),
                  f"NODES EXPLORED shown ({s.nodes_explored}) == real A* closed set")
            check(set(s.path) == set(plan.path[1:]), "path drawn on the grid == A* path cells")
        if s.path_kind == "return" and return_stats is None and s.astar_status == "FOLLOWING PATH":
            return_stats = (s.path_length, s.nodes_explored)
            check(s.carrying_id == first_target, f"robot carries Human #{first_target} while the RETURN path is displayed")
        if s.carrying_id and picked_at is None:
            picked_at = c.model.robot.pos
        if c.model.robot.pos != positions[-1]:
            check_step = manhattan(c.model.robot.pos, positions[-1]) == 1
            assert check_step, "robot teleported!"
            positions.append(c.model.robot.pos)
        if s.rescued > prev_rescued:
            delivered_events += 1
            prev_rescued = s.rescued
            if delivered_events == 1:
                check(c.model.victims[first_target - 1].status == "DELIVERED", f"Human #{first_target} becomes DELIVERED")
                check(s.score >= 200, f"score increased (now {s.score})")
                check(s.rescued == 1, "rescued counter = 1 / 3")
    check(first_target is not None, f"AI identified the nearest human (Human #{first_target}) as first target")
    check(seen_closed, "A* search visualisation (explored cells) appeared")
    check(seen_final_path and first_stats is not None, f"final path appeared (len={first_stats[0]}, nodes={first_stats[1]})")
    check(return_stats is not None, f"NEW A* return path appeared (len={return_stats[0]}, nodes={return_stats[1]})")
    check(picked_at is not None, f"pick-up happened at {picked_at}")
    check(any(t.startswith("RETURN TO SAFE ZONE") for t in trace), f"objective changed to SAFE ZONE: {trace[:4]}")
    check(delivered_events == 3 and c.state == MissionState.COMPLETED, "AI repeated for every human -> MISSION COMPLETE")
    check(all(manhattan(a, b) == 1 for a, b in zip(positions, positions[1:])),
          f"robot moved cell-by-cell ({len(positions) - 1} single-cell moves, no teleport)")
    check(c.score.time_bonus > 0 and c.snapshot().score == c.score.score, "score includes time bonus")


def test_all_levels_ai() -> None:
    print("\n[4] AI COMPLETES EVERY LEVEL BEFORE THE TIMER (NORMAL speed)")
    for lv in all_levels():
        c = GameController(lv.number, MODE_AI, "NORMAL")
        c.start_game()
        run_ai(c, 0.05)
        s = c.snapshot()
        check(c.state == MissionState.COMPLETED and s.rescued == lv.human_count,
              f"Level {lv.number}: COMPLETED {s.rescued}/{s.total_humans}, time left {s.time_text}, score {s.score}")


def test_mechanics() -> None:
    print("\n[5] PICKUP / DELIVERY / TIMER / PAUSE / RESET / LEVEL SELECT")
    # pickup + delivery explicit
    c = GameController(1, MODE_AI)
    c.start_game()
    v = c.find_next_target()
    check(v is not None and v.status == "WAITING", f"find_next_target -> HUMAN #{v.vid}")
    res = c.plan_path_to_human()
    check(res.found, "plan_path_to_human found a route")
    cands = c.snapshot().candidates
    check(min(x[3] for x in cands if x[3] is not None) == res.cost, "chosen human has the cheapest A* cost")
    run_until = 0
    while c.model.robot.carrying is None and run_until < 5000:
        c.execute_ai_step(); run_until += 1
    check(c.model.robot.carrying is v and v.status == "RESCUED", "pickup_human: human RESCUED & carried")
    check(c.state == MissionState.RETURNING and c.target_kind == "safe", "state RETURNING, target SAFE ZONE")
    check(c.plan is not None and c.plan.goal in c.model.safe_cells, "NEW A* plan targets the safe zone")
    while c.model.robot.carrying is not None and run_until < 9000:
        c.execute_ai_step(); run_until += 1
    check(v.status == "DELIVERED" and c.model.delivered_count() == 1, "deliver_human: human DELIVERED")
    check(c.state in (MissionState.RUNNING, MissionState.RESCUING), "robot available for next mission")
    check(c.pickup_human() is False, "pickup with no human here is handled")
    check(c.deliver_human() is False, "deliver with nothing carried is handled")

    # timer
    c = GameController(7, MODE_MANUAL)
    c.start_game()
    for _ in range(100):
        c.tick(0.5)
    check(c.snapshot().time_left == 75 - 50, "timer counts down while running (75s -> 25s after 50s)")
    check(c.snapshot().time_text == "00:25", "clock text mm:ss -> 00:25")
    c = GameController(7, MODE_AI)
    c.start_game()
    for _ in range(20):
        c.tick(0.1)
    c.pause_game()
    t = c.timer.remaining
    pos = c.model.robot.pos
    for _ in range(50):
        c.tick(0.5)
    check(c.state == MissionState.PAUSED and c.timer.remaining == t, "PAUSE freezes the timer")
    check(c.model.robot.pos == pos, "PAUSE freezes the AI")
    check(c.resume_game() and c.state in ACTIVE_STATES, "RESUME continues")
    for _ in range(20):
        c.tick(0.1)
    check(c.timer.remaining < t and c.model.robot.pos != pos, "after RESUME timer and AI run again")
    c = GameController(1, MODE_MANUAL)
    c.start_game()
    c.timer.remaining = 0.2
    c.tick(0.3)
    check(c.state == MissionState.FAILED and "FAILED" in c.message, "timer 00:00 -> MISSION FAILED")
    check(c.snapshot().time_text == "00:00", "clock shows 00:00")
    check(not c.manual_move(0, 1), "game stopped after failure")
    c.reset_game()
    check(c.state == MissionState.RESET and c.timer.remaining == 120, "restart after failure works")

    # reset wipes everything
    c = GameController(3, MODE_AI)
    c.start_game()
    for _ in range(400):
        c.tick(0.1)
    dirty = c.snapshot()
    check(dirty.score > 0 or dirty.moves > 0, "game was played (state is dirty)")
    c.reset_game()
    s = c.snapshot()
    lv = get_level(3)
    check(s.robot_pos == lv.robot_start, "RESET: robot position restored")
    check(all(h[2] == "WAITING" and h[1] == lv.humans[i] for i, h in enumerate(s.humans)), "RESET: humans restored")
    check(s.score == 0 and s.rescued == 0 and s.moves == 0 and s.time_left == lv.time_limit, "RESET: score/timer/progress")
    check(s.path == () and not s.closed and not s.open and s.target_id == 0 and s.nodes_explored == 0,
          "RESET: path, search visualisation, target cleared")
    check(s.state == "RESET" and s.carrying_id == 0, "RESET: status RESET, nothing carried")

    # level selection
    c = GameController(1, MODE_MANUAL)
    for n in range(1, 10):
        check(c.select_level(n) and c.snapshot().level_number == n
              and c.snapshot().width == get_level(n).width, f"select_level({n}) loads level {n}")
    check(not c.select_level(0) and not c.select_level(99) and c.level_number == 9, "invalid level ignored with message")
    check("Invalid level" in c.message, f"message: '{c.message}'")
    c.select_level(1)
    c.manual_move(1, 0)
    c.select_level(2)
    check(c.snapshot().score == 0 and c.moves == 0 and c.state == MissionState.READY, "switching level resets state")

    # pause/resume invalid use
    c = GameController(1)
    check(not c.pause_game() and not c.resume_game(), "pause/resume when not applicable are harmless")
    check(c.start_game(), "start works once")
    check(not c.start_game(), "second start refused (no double start)")

    # AI stalled when no path
    c = GameController(1, MODE_AI)
    c.start_game()
    check(c.snapshot().astar_status == "IDLE", "A* status IDLE before planning")

    # mid-mission mode switch
    c = GameController(1, MODE_AI)
    c.start_game()
    for _ in range(40):
        c.tick(0.1)
    c.set_mode(MODE_MANUAL)
    s = c.snapshot()
    check(s.mode == MODE_MANUAL and c.model.robot.route == [], "AI -> MANUAL switch cancels the AI route")
    p = c.model.robot.pos
    check(c.manual_move(0, 1) or c.manual_move(1, 0) or c.manual_move(0, -1) or c.manual_move(-1, 0), "manual control continues")


def test_imports() -> None:
    print("\n[6] STRUCTURE")
    import importlib
    for mod in ("model.rescue_model", "model.robot_agent", "model.victim_agent", "model.obstacle_agent",
                "ai.astar", "ai.path_planner", "ai.decision_engine",
                "game.game_controller", "game.levels", "game.scoring", "game.timer"):
        importlib.import_module(mod)
    check(True, "all non-UI modules import without circular-import errors")
    import mesa
    m = RescueModel(get_level(1))
    check(isinstance(m, mesa.Model) and all(isinstance(a, mesa.Agent) for a in m.agents), "Mesa model & agents are used")
    names = {type(a).__name__ for a in m.agents}
    check({"RobotAgent", "VictimAgent", "ObstacleAgent", "SafeZoneAgent"} <= names, f"agent types: {sorted(names)}")


def main() -> None:
    print("== ROBOT RESCUE MISSION - SELF TEST ==")
    test_imports()
    test_levels()
    test_astar()
    test_ai_acceptance_level1()
    test_all_levels_ai()
    test_mechanics()
    print(f"\n*** ALL {passed} CHECKS PASSED ***")
    print("LOGIC TESTED: levels, A*, AI mission loop, pickup, delivery, win, timer, pause/resume, reset, level selection.")
    print("BROWSER UI TESTED: not covered by this script (run the app and see README / ui_smoke_test.py).")


if __name__ == "__main__":
    main()
