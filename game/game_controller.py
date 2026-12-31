"""Central game controller: ties Mesa model, A* AI, score, timer and UI state."""
from __future__ import annotations

import math
import threading
from collections import deque
from dataclasses import dataclass, field
from enum import Enum

from ai.astar import AStarResult, Cell, manhattan
from ai.decision_engine import OBJ_DONE, OBJ_RESCUE, OBJ_RETURN, DecisionEngine
from ai.path_planner import PathPlanner
from game.levels import DIFFICULTIES, LevelData, difficulty_of, get_level
from game.scoring import ScoreKeeper
from game.timer import GameTimer
from model.rescue_model import RescueModel
from model.victim_agent import DELIVERED, RESCUED, WAITING


class MissionState(str, Enum):
    READY = "READY"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    RESCUING = "RESCUING"
    RETURNING = "RETURNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    RESET = "RESET"


ACTIVE_STATES = (MissionState.RUNNING, MissionState.RESCUING, MissionState.RETURNING)
IDLE_STATES = (MissionState.READY, MissionState.RESET)

MODE_MANUAL = "MANUAL PILOT"
MODE_AI = "AI AUTONOMOUS"

# seconds per AI step (one cell per step)
SPEEDS = {"SLOW": 0.20, "NORMAL": 0.12, "FAST": 0.06}
SEARCH_FRAMES = 8               # how many frames the A* replay takes
SEARCH_FRAME_FACTOR = 0.5       # a search frame is faster than a movement step

PHASE_IDLE = "IDLE"
PHASE_SEARCHING = "SEARCHING"
PHASE_MOVING = "MOVING"


@dataclass(frozen=True)
class GameSnapshot:
    """Immutable copy of everything the UI shows (new object => Solara re-renders)."""

    level_number: int
    level_name: str
    level_description: str
    difficulty: str
    width: int
    height: int
    obstacles: dict
    safe_cells: frozenset
    mode: str
    speed: str
    state: str
    message: str
    objective: str
    robot_pos: Cell
    carrying_id: int
    humans: tuple                   # (id, pos, status)
    target_kind: str                # "", "human", "safe"
    target_id: int
    target_pos: Cell | None
    distance: int
    path_kind: str                  # "", "rescue", "return"
    path: tuple                     # remaining cells still to visit
    path_length: int
    path_remaining: int
    path_cost: int
    closed: frozenset
    open: frozenset
    nodes_explored: int
    astar_status: str
    last_expand: tuple | None       # (cell, g, h, f)
    candidates: tuple               # (id, pos, manhattan, path_cost|None)
    human_paths: tuple              # (id, path, cost, found) - live A* route to every waiting human
    safe_path: tuple                 # live A* route to safe zone when carrying a human
    score: int
    rescued: int                    # delivered
    picked: int                     # currently carried (0/1)
    total_humans: int
    time_text: str
    time_left: int
    time_limit: int
    moves: int
    invalid_moves: int
    hint: bool
    log: tuple
    breakdown: tuple                # (label, points)
    ai_stalled: bool


class GameController:
    def __init__(self, level_number: int = 1, mode: str = MODE_MANUAL,
                 speed: str = "NORMAL") -> None:
        self._lock = threading.RLock()
        self.mode = mode
        self.speed = speed if speed in SPEEDS else "NORMAL"
        self.hint_enabled = False
        self.level_number = 1
        self._load(level_number if self._valid_level(level_number) else 1)

    # ------------------------------------------------------------- loading
    @staticmethod
    def _valid_level(n) -> bool:
        return isinstance(n, int) and any(n in v for v in DIFFICULTIES.values())

    def _load(self, number: int) -> None:
        """(Re)build the complete game state for a level - nothing is kept."""
        level: LevelData = get_level(number)
        self.level_number = number
        self.level = level
        self.model = RescueModel(level)
        self.planner = PathPlanner(self.model)
        self.engine = DecisionEngine(self.planner)
        self.timer = GameTimer(level.time_limit)
        self.score = ScoreKeeper()
        self.state = MissionState.READY
        self._prev_state = MissionState.READY
        self.message = f"Level {number} loaded - use Arrows/WASD (Manual) or switch to AI AUTONOMOUS & START"
        self.log: deque[str] = deque(maxlen=7)
        self.plan = None
        self.last_path_length = 0
        self.last_path_cost = 0
        self.last_nodes_explored = 0
        self._overlay_cache_key = None
        self._overlay_cache_val = ((), ())
        self._clear_plan()
        self.candidates: list = []
        self.ai_accum = 0.0
        self.ai_stalled = False
        self.moves = 0
        self.invalid_moves = 0
        self._leg_start: Cell = level.robot_start
        self._leg_moves = 0

    def _clear_plan(self) -> None:
        # Preserve the most recent genuine A* metrics when the active route is cleared.
        if getattr(self, "plan", None) is not None and self.plan.found:
            self.last_path_length = self.plan.path_length
            self.last_path_cost = self.plan.cost
            self.last_nodes_explored = self.plan.nodes_explored
        elif not hasattr(self, "last_path_length"):
            self.last_path_length = 0
            self.last_path_cost = 0
            self.last_nodes_explored = 0
        self.target = None            # VictimAgent or None
        self.target_kind = ""         # "human" | "safe" | ""
        self.target_pos: Cell | None = None
        self.plan: AStarResult | None = None
        self.path_kind = ""
        self.phase = PHASE_IDLE
        self.reveal_idx = 0
        self.hint_path: list[Cell] = []
        if hasattr(self, "model"):
            self.model.robot.route = []

    def _log(self, text: str) -> None:
        self.log.appendleft(f"[{self.timer.text}] {text}")

    # ------------------------------------------------- level / mode control
    def select_level(self, number: int) -> bool:
        with self._lock:
            if not self._valid_level(number):
                self.message = f"Invalid level: {number!r}"
                return False
            self._load(number)
            self._update_hint()
            return True

    def next_level(self) -> bool:
        return self.select_level(self.level_number + 1) if self.level_number < 9 else False

    def set_mode(self, mode: str) -> None:
        with self._lock:
            if mode not in (MODE_MANUAL, MODE_AI) or mode == self.mode:
                return
            self.mode = mode
            self._clear_plan()
            self.ai_accum = 0.0
            self.ai_stalled = False
            self.message = f"Mode: {mode}"
            if mode == MODE_MANUAL:
                self._update_hint()

    def set_speed(self, speed: str) -> None:
        with self._lock:
            if speed in SPEEDS:
                self.speed = speed

    def set_hint(self, enabled: bool) -> None:
        with self._lock:
            self.hint_enabled = bool(enabled)
            if self.mode == MODE_MANUAL:
                if enabled:
                    self._update_hint()
                else:
                    self._clear_plan()

    # ------------------------------------------------------- mission control
    def start_game(self) -> bool:
        with self._lock:
            if self.state not in IDLE_STATES:
                self.message = f"Cannot start: mission is {self.state.value}"
                return False
            self.state = MissionState.RUNNING
            self.timer.start()
            self.ai_accum = 0.0
            self.ai_stalled = False
            self.message = (
                "Mission started - use Arrow keys / WASD / D-pad to move R"
                if self.mode == MODE_MANUAL
                else "AI mission started - robot navigating with A*"
            )
            self._log(f"Mission started ({self.mode})")
            self._sync_state()
            self._update_hint()
            return True

    def pause_game(self) -> bool:
        with self._lock:
            if self.state not in ACTIVE_STATES:
                self.message = "Nothing to pause"
                return False
            self._prev_state = self.state
            self.state = MissionState.PAUSED
            self.timer.stop()
            self.message = "Mission paused"
            return True

    def resume_game(self) -> bool:
        with self._lock:
            if self.state != MissionState.PAUSED:
                self.message = "Mission is not paused"
                return False
            self.state = self._prev_state
            self.timer.start()
            self.message = "Mission resumed"
            self._sync_state()
            return True

    def reset_game(self) -> None:
        """Complete reset of the CURRENT level (positions, humans, score, timer ...)."""
        with self._lock:
            self._load(self.level_number)
            self.state = MissionState.RESET
            self.message = "RESET: level reloaded - press START MISSION or Arrow keys"
            self._update_hint()

    def _sync_state(self) -> None:
        if self.state in ACTIVE_STATES:
            if self.model.robot.carrying is not None:
                self.state = MissionState.RETURNING
            elif self.mode == MODE_MANUAL or self.target is not None:
                self.state = MissionState.RESCUING
            else:
                self.state = MissionState.RUNNING

    # ----------------------------------------------------------- manual mode
    def manual_move(self, dx: int, dy: int) -> bool:
        """Move the robot exactly one cell (manual pilot)."""
        with self._lock:
            if self.mode != MODE_MANUAL:
                self.message = "Switch to MANUAL PILOT to use the control pad"
                return False
            if self.state in (MissionState.COMPLETED, MissionState.FAILED):
                self.message = f"Mission {self.state.value} - press RESET"
                return False
            if self.state == MissionState.PAUSED:
                self.message = "Mission paused - press RESUME"
                return False
            if self.state in IDLE_STATES:
                self.start_game()
            ok, msg = self.model.robot.move_by(int(dx), int(dy))
            if not ok:
                self.invalid_moves += 1
                self.score.invalid_move()
                self.message = msg
                return False
            self.moves += 1
            self._leg_moves += 1
            self.message = f"Moved to {self.model.robot.pos}"
            self._arrival_checks()
            self._update_hint()
            self._sync_state()
            return True

    # ------------------------------------------------------ planning (A*)
    def find_next_target(self):
        """Pick the nearest reachable WAITING human using A* costs."""
        with self._lock:
            decision = self.engine.choose_nearest_human(self.model)
            self.candidates = [(c.victim_id, c.pos, c.manhattan, c.path_cost)
                               for c in decision.candidates]
            self.target = decision.victim
            self.target_kind = "human" if decision.victim else ""
            self.target_pos = decision.victim.pos if decision.victim else None
            if decision.victim is None:
                self.message = decision.message
            else:
                self._log(f"Target: HUMAN #{decision.victim.vid}")
            return decision.victim

    def plan_path_to_human(self) -> AStarResult | None:
        with self._lock:
            if self.target is None or self.target.status != WAITING:
                self.message = "Invalid target"
                return None
            res = self.planner.plan_to_human(self.model.robot.pos, self.target)
            self._install_plan(res, "rescue", f"HUMAN #{self.target.vid}")
            return res

    def plan_path_to_safe_zone(self) -> AStarResult | None:
        with self._lock:
            res = self.planner.plan_to_safe_zone(self.model.robot.pos)
            self.target = None
            self.target_kind = "safe"
            self.target_pos = res.goal if res.found else None
            self._install_plan(res, "return", "SAFE ZONE")
            return res

    def _install_plan(self, res: AStarResult, kind: str, label: str) -> None:
        self.plan = res
        self.path_kind = kind
        self.reveal_idx = 0
        if not res.found:
            self.phase = PHASE_IDLE
            self.model.robot.route = []
            self.ai_stalled = True
            self.message = f"No path to {label}: {res.reason}"
            self._log(f"A* failed: {res.reason}")
            return
        self.model.robot.route = list(res.path[1:])
        self.phase = PHASE_SEARCHING
        self.message = f"A* searching path to {label}"
        self._log(f"A* to {label}: {res.path_length} moves, {res.nodes_explored} nodes")
        self._sync_state()

    def _update_hint(self) -> None:
        """Manual mode: optional A* hint showing the best route to the objective."""
        if self.mode != MODE_MANUAL or not self.hint_enabled:
            return
        if self.state in (MissionState.COMPLETED, MissionState.FAILED):
            self._clear_plan()
            return
        robot = self.model.robot
        res = None
        if robot.carrying is not None:
            res = self.planner.plan_to_safe_zone(robot.pos)
            self.target, self.target_kind = None, "safe"
            self.target_pos = res.goal if res.found else None
            self.path_kind = "return"
        else:
            decision = self.engine.choose_nearest_human(self.model)
            self.candidates = [(c.victim_id, c.pos, c.manhattan, c.path_cost)
                               for c in decision.candidates]
            self.target = decision.victim
            self.target_kind = "human" if decision.victim else ""
            self.target_pos = decision.victim.pos if decision.victim else None
            res = decision.result
            self.path_kind = "rescue"
        self.plan = res
        if res is not None and res.found:
            self.hint_path = list(res.path[1:])
            self.reveal_idx = len(res.events)
        else:
            self.hint_path = []
            self.reveal_idx = 0

    # --------------------------------------------------------- AI execution
    def execute_ai_step(self) -> bool:
        """Perform ONE AI step (plan, replay one search frame, or move one cell)."""
        with self._lock:
            if self.mode != MODE_AI or self.state not in ACTIVE_STATES:
                return False
            if self.ai_stalled:
                return False
            robot = self.model.robot
            objective = self.engine.objective(self.model)
            if objective == OBJ_DONE:
                return self.check_win()

            if self.phase == PHASE_IDLE:
                if objective == OBJ_RETURN:
                    self.plan_path_to_safe_zone()
                else:
                    if self.find_next_target() is None:
                        self.ai_stalled = True
                        self.message = "No reachable human - AI stopped"
                        return True
                    self.plan_path_to_human()
                self._sync_state()
                return True

            if self.phase == PHASE_SEARCHING:
                total = len(self.plan.events) if self.plan else 0
                chunk = max(1, math.ceil(total / SEARCH_FRAMES))
                self.reveal_idx = min(total, self.reveal_idx + chunk)
                if self.reveal_idx >= total:
                    self.phase = PHASE_MOVING
                    self.message = ("Path found - following route" if self.plan.found
                                    else "No path")
                return True

            # PHASE_MOVING ------------------------------------------------
            if robot.route:
                before = robot.pos
                self.model.step()                      # Mesa: robot moves ONE cell
                if robot.pos != before:
                    self.moves += 1
                    self._leg_moves += 1
                    self.message = f"Moved to {robot.pos}"
            else:
                robot.route = []
            if not robot.route:
                self._arrival_checks()
                if self.state in ACTIVE_STATES and self.phase == PHASE_MOVING:
                    # arrived but nothing happened (should not occur) -> replan
                    self.phase = PHASE_IDLE
            return True

    def _arrival_checks(self) -> None:
        """Pick up / deliver when the robot stands on a human / the safe zone."""
        robot = self.model.robot
        if robot.carrying is None:
            victim = self.model.victim_at(robot.pos, WAITING)
            if victim is not None and (self.mode == MODE_MANUAL or victim is self.target):
                self.pickup_human(victim)
            elif victim is not None and self.mode == MODE_AI:
                self.pickup_human(victim)          # walked over another human: take it
        else:
            if self.model.victim_at(robot.pos, WAITING) is not None:
                self.message = f"Already carrying HUMAN #{robot.carrying.vid} - deliver first"
            if self.model.is_safe_cell(robot.pos):
                self.deliver_human()

    def pickup_human(self, victim=None) -> bool:
        with self._lock:
            robot = self.model.robot
            victim = victim or self.model.victim_at(robot.pos, WAITING)
            if victim is None:
                self.message = "No human here"
                return False
            if victim.status != WAITING:
                self.message = f"HUMAN #{victim.vid} already rescued"
                return False
            if not robot.pick_up(victim):
                self.message = "Cannot pick up human"
                return False
            self.score.pickup()
            optimal = self._optimal_cost(self._leg_start, victim.pos)
            bonus = self.score.efficiency(self._leg_moves, optimal)
            self.message = f"HUMAN #{victim.vid} picked up (+100, efficiency +{bonus})"
            self._log(f"Picked up HUMAN #{victim.vid}")
            self._leg_start, self._leg_moves = robot.pos, 0
            self._clear_plan()
            self.target, self.target_kind = None, "safe"
            if self.mode == MODE_AI:
                self.plan_path_to_safe_zone()         # NEW A* search to the safe zone
            self._sync_state()
            return True

    def deliver_human(self) -> bool:
        with self._lock:
            robot = self.model.robot
            if robot.carrying is None:
                self.message = "Not carrying a human"
                return False
            if not self.model.is_safe_cell(robot.pos):
                self.message = "Not in the safe zone"
                return False
            optimal = self._optimal_cost(self._leg_start, self.model.safe_cells)
            vid = robot.drop_off().vid
            self.score.delivery()
            bonus = self.score.efficiency(self._leg_moves, optimal)
            self.message = f"HUMAN #{vid} delivered (+100, efficiency +{bonus})"
            self._log(f"Delivered HUMAN #{vid}")
            self._leg_start, self._leg_moves = robot.pos, 0
            self._clear_plan()
            if not self.check_win():
                self._sync_state()
            return True

    def _optimal_cost(self, start: Cell, goal) -> int:
        res = self.planner.plan(start, goal)
        return res.cost if res.found else 0

    # --------------------------------------------------------- win / lose
    def check_win(self) -> bool:
        with self._lock:
            if self.state in (MissionState.COMPLETED, MissionState.FAILED):
                return self.state == MissionState.COMPLETED
            if not self.model.all_delivered():
                return False
            bonus = self.score.finish_bonus(self.timer.seconds_left)
            self.state = MissionState.COMPLETED
            self.timer.stop()
            self._clear_plan()
            self.message = f"MISSION COMPLETE! time bonus +{bonus}"
            self._log("MISSION COMPLETE")
            return True

    def check_lose(self) -> bool:
        with self._lock:
            if self.state in (MissionState.COMPLETED, MissionState.FAILED):
                return self.state == MissionState.FAILED
            if self.state in ACTIVE_STATES and self.timer.expired:
                self.state = MissionState.FAILED
                self.timer.stop()
                self._clear_plan()
                self.message = "MISSION FAILED - time is up"
                self._log("MISSION FAILED (timer)")
                return True
            return False

    # -------------------------------------------------------------- ticking
    def tick(self, dt: float) -> bool:
        """Advance real time by ``dt`` seconds. Returns True if the UI must refresh."""
        with self._lock:
            if self.state not in ACTIVE_STATES:
                return False
            dt = min(max(dt, 0.0), 0.5)
            before = self.timer.seconds_left
            self.timer.tick(dt)
            changed = self.timer.seconds_left != before
            if self.check_lose():
                return True
            if self.mode == MODE_AI and not self.ai_stalled:
                self.ai_accum += dt
                for _ in range(6):
                    interval = SPEEDS[self.speed] * (
                        SEARCH_FRAME_FACTOR if self.phase == PHASE_SEARCHING else 1.0)
                    if self.ai_accum < interval or self.state not in ACTIVE_STATES:
                        break
                    self.ai_accum -= interval
                    changed |= self.execute_ai_step()
            return changed

    # ------------------------------------------------------------ snapshot
    def snapshot(self) -> GameSnapshot:
        with self._lock:
            m = self.model
            robot = m.robot
            plan = self.plan
            closed: set = set()
            opened: set = set()
            last = None
            nodes = 0
            if plan is not None:
                upto = min(self.reveal_idx, len(plan.events))
                for ev in plan.events[:upto]:
                    if ev.kind == "open":
                        opened.add(ev.node)
                    else:
                        closed.add(ev.node)
                        opened.discard(ev.node)
                        last = (ev.node, ev.g, ev.h, ev.g + ev.h)
                nodes = len(closed)
            path = tuple(robot.route) if self.mode == MODE_AI else tuple(self.hint_path)
            if self.state in (MissionState.COMPLETED, MissionState.FAILED):
                path = ()

            if plan is None:
                astar_status = "IDLE"
            elif not plan.found:
                astar_status = "NO PATH"
            elif self.mode == MODE_MANUAL:
                astar_status = "HINT"
            elif self.phase == PHASE_SEARCHING:
                astar_status = "SEARCHING"
            elif robot.route:
                astar_status = "FOLLOWING PATH"
            else:
                astar_status = "PATH FOUND"

            objective_kind = self.engine.objective(m)
            if self.state == MissionState.COMPLETED:
                objective = "MISSION COMPLETE"
            elif self.state == MissionState.FAILED:
                objective = "MISSION FAILED"
            elif objective_kind == OBJ_RETURN:
                objective = f"RETURN TO SAFE ZONE (HUMAN #{robot.carrying.vid})"
            elif self.target is not None and self.target_kind == "human":
                objective = f"RESCUE HUMAN #{self.target.vid}"
            elif objective_kind == OBJ_RESCUE:
                objective = "RESCUE HUMAN"
            else:
                objective = "MISSION COMPLETE"

            target_pos = self.target_pos
            if self.target_kind == "human" and self.target is not None:
                target_pos = self.target.pos
            distance = manhattan(robot.pos, target_pos) if target_pos else 0
            if self.target_kind == "safe" and robot.carrying is not None:
                target_pos = plan.goal if plan is not None and plan.found else target_pos

            # Live A* overlays for EVERY waiting human (cached until robot/victim/state changes
            # so timer ticks and search-frame refreshes don't re-run 4-5 full A* searches on 20x20 maps).
            finished = self.state in (MissionState.COMPLETED, MissionState.FAILED)
            carrying_id = robot.carrying.vid if robot.carrying else 0
            waiting_ids = tuple(v.vid for v in m.victims if v.status == WAITING)
            cache_key = (self.level_number, robot.pos, carrying_id, waiting_ids, finished)
            if cache_key == getattr(self, "_overlay_cache_key", None):
                human_paths, safe_path = self._overlay_cache_val
            else:
                computed_human_paths = []
                computed_safe_path = ()
                if not finished:
                    if robot.carrying is None:
                        for victim in m.victims:
                            if victim.status != WAITING:
                                continue
                            live = self.planner.plan_to_human(robot.pos, victim)
                            computed_human_paths.append((victim.vid, tuple(live.path), live.cost, live.found))
                    else:
                        live = self.planner.plan_to_safe_zone(robot.pos)
                        computed_safe_path = tuple(live.path) if live.found else ()
                human_paths = tuple(computed_human_paths)
                safe_path = computed_safe_path
                self._overlay_cache_key = cache_key
                self._overlay_cache_val = (human_paths, safe_path)

            breakdown = (("Rescue pickups", self.score.rescue_points),
                         ("Deliveries", self.score.delivery_points),
                         ("Path efficiency", self.score.efficiency_points),
                         ("Time bonus", self.score.time_bonus),
                         ("Penalties", -self.score.penalties))

            return GameSnapshot(
                level_number=self.level_number, level_name=self.level.name,
                level_description=self.level.description,
                difficulty=difficulty_of(self.level_number),
                width=m.width, height=m.height, obstacles={c: a.kind for c, a in m.obstacles.items()},
                safe_cells=frozenset(m.safe_cells),
                mode=self.mode, speed=self.speed, state=self.state.value, message=self.message,
                objective=objective, robot_pos=robot.pos,
                carrying_id=robot.carrying.vid if robot.carrying else 0,
                humans=tuple((v.vid, v.pos, v.status) for v in m.victims),
                target_kind=self.target_kind,
                target_id=self.target.vid if self.target is not None else 0,
                target_pos=target_pos, distance=distance,
                path_kind=self.path_kind if path else "",
                path=path,
                path_length=plan.path_length if plan is not None and plan.found else self.last_path_length,
                path_remaining=len(path),
                path_cost=plan.cost if plan is not None and plan.found else self.last_path_cost,
                closed=frozenset(closed), open=frozenset(opened),
                nodes_explored=nodes if plan is not None else self.last_nodes_explored, astar_status=astar_status, last_expand=last,
                candidates=tuple(self.candidates), human_paths=tuple(human_paths), safe_path=safe_path,
                score=self.score.score, rescued=m.delivered_count(),
                picked=1 if robot.carrying else 0, total_humans=len(m.victims),
                time_text=self.timer.text, time_left=self.timer.seconds_left,
                time_limit=int(self.timer.limit), moves=self.moves,
                invalid_moves=self.invalid_moves, hint=self.hint_enabled,
                log=tuple(self.log), breakdown=breakdown, ai_stalled=self.ai_stalled,
            )
