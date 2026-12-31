"""Level definitions and the solvable-by-construction level generator.

Each of the 9 levels is described by a :class:`LevelSpec`.  The map itself is
produced by a *seeded* generator (so the same level is always identical) that
places

* barrier walls with gaps (blocked corridors),
* buildings (rectangular blocks),
* rubble piles (single cells),

and then **validates the result with A\\***:

* robot -> every human must be reachable,
* every human -> safe zone must be reachable,
* no object may sit inside an obstacle, no duplicates,
* total rescue distance must fit comfortably into the level timer.

A candidate map is rejected and the generator tries the next attempt until a
valid one is found, so an unsolvable level can never be started.
"""
from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field
from functools import lru_cache

from ai.astar import Cell, astar, manhattan

KIND_WALL = "wall"
KIND_BUILDING = "building"
KIND_RUBBLE = "rubble"

# Used to keep the generated levels finishable by the AI at "NORMAL" speed.
NORMAL_STEP_SECONDS = 0.12
MOVE_BUDGET_RATIO = 0.5       # at most 50 % of the timer may be spent walking


@dataclass(frozen=True)
class LevelData:
    number: int
    name: str
    difficulty: str
    description: str
    width: int
    height: int
    time_limit: int
    obstacles: dict = field(default_factory=dict)   # Cell -> kind
    safe_cells: tuple = ()
    robot_start: Cell = (1, 1)
    humans: tuple = ()

    @property
    def human_count(self) -> int:
        return len(self.humans)


@dataclass(frozen=True)
class LevelSpec:
    number: int
    name: str
    difficulty: str
    description: str
    size: int
    humans: int
    time_limit: int
    seed: int
    buildings: int
    rubble: int
    barriers: int
    safe_pos: str
    min_dist: int
    max_dist: int
    detours: int          # how many humans must require a real detour


SPECS: list[LevelSpec] = [
    # ------------------------------------------------------------- EASY
    LevelSpec(1, "Training Yard", "EASY", "Open yard with a few collapsed buildings.",
              15, 3, 120, 101, 4, 6, 0, "BL", 6, 14, 0),
    LevelSpec(2, "Debris Field", "EASY", "More rubble and the first blocked corridor.",
              15, 3, 120, 202, 6, 8, 1, "BL", 7, 15, 1),
    LevelSpec(3, "Harbor Gate", "EASY", "Two barrier lines force the robot through gaps.",
              15, 3, 120, 303, 7, 10, 2, "BR", 8, 16, 2),
    # ----------------------------------------------------------- MEDIUM
    LevelSpec(4, "City Block", "MEDIUM", "Larger district with many buildings.",
              20, 4, 100, 404, 8, 12, 2, "ML", 9, 22, 2),
    LevelSpec(5, "Collapsed Mall", "MEDIUM", "Winding corridors between barrier walls.",
              20, 4, 100, 505, 9, 14, 2, "BL", 10, 24, 3),
    LevelSpec(6, "Industrial Zone", "MEDIUM", "Dense warehouses, narrow gaps.",
              20, 4, 100, 606, 12, 22, 3, "BR", 10, 24, 3),
    # ------------------------------------------------------------- HARD
    LevelSpec(7, "Maze District", "HARD", "Many barrier walls: routes need real planning.",
              20, 5, 75, 707, 12, 20, 4, "BL", 10, 24, 4),
    LevelSpec(8, "Ruined Metropolis", "HARD", "Dense ruins, 5 victims, little time.",
              20, 5, 75, 808, 12, 22, 4, "TL", 10, 24, 4),
    LevelSpec(9, "Ground Zero", "HARD", "Central base, the toughest layout.",
              20, 5, 75, 909, 13, 26, 5, "BC", 10, 24, 4),
]

DIFFICULTIES: dict[str, list[int]] = {
    "EASY": [1, 2, 3],
    "MEDIUM": [4, 5, 6],
    "HARD": [7, 8, 9],
}


# ----------------------------------------------------------------- helpers
def _safe_rect(pos: str, w: int, h: int) -> tuple[int, int]:
    """Lower-left corner of the 3x3 safe zone."""
    table = {
        "BL": (0, 0),
        "BR": (w - 3, 0),
        "TL": (0, h - 3),
        "TR": (w - 3, h - 3),
        "ML": (0, h // 2 - 1),
        "BC": (w // 2 - 1, 0),
        "C": (w // 2 - 1, h // 2 - 1),
    }
    return table[pos]


def _bfs(start_cells, width: int, height: int, blocked) -> dict[Cell, int]:
    dist: dict[Cell, int] = {}
    q: deque[Cell] = deque()
    for c in start_cells:
        dist[c] = 0
        q.append(c)
    while q:
        x, y = q.popleft()
        for dx, dy in ((0, 1), (0, -1), (-1, 0), (1, 0)):
            n = (x + dx, y + dy)
            if 0 <= n[0] < width and 0 <= n[1] < height and n not in dist and n not in blocked:
                dist[n] = dist[(x, y)] + 1
                q.append(n)
    return dist


# --------------------------------------------------------------- validation
def validate_level(level: LevelData) -> list[str]:
    """Return a list of problems (empty list == the level is valid & solvable).

    Uses the project's own A* to prove that every required route exists.
    """
    problems: list[str] = []
    w, h = level.width, level.height

    def inside(c: Cell) -> bool:
        return 0 <= c[0] < w and 0 <= c[1] < h

    safe = list(level.safe_cells)
    if not safe:
        problems.append("no safe zone")
    if len(set(safe)) != len(safe):
        problems.append("duplicate safe-zone cells")
    for c in safe:
        if not inside(c):
            problems.append(f"safe cell {c} outside grid")
        if c in level.obstacles:
            problems.append(f"safe cell {c} inside obstacle")
    if not inside(level.robot_start):
        problems.append("robot outside grid")
    if level.robot_start in level.obstacles:
        problems.append("robot inside obstacle")
    for c in level.obstacles:
        if not inside(c):
            problems.append(f"obstacle {c} outside grid")
    if len(level.humans) != len(set(level.humans)):
        problems.append("duplicate human positions")
    for i, c in enumerate(level.humans, start=1):
        if not inside(c):
            problems.append(f"human {i} outside grid")
        if c in level.obstacles:
            problems.append(f"human {i} inside obstacle")
        if c == level.robot_start:
            problems.append(f"human {i} on robot start")
        if c in safe:
            problems.append(f"human {i} already in safe zone")
    if problems:
        return problems

    blocked = lambda c: c in level.obstacles  # noqa: E731
    for i, c in enumerate(level.humans, start=1):
        r1 = astar(level.robot_start, c, w, h, blocked)
        if not r1.found:
            problems.append(f"robot cannot reach human {i}")
        r2 = astar(c, safe, w, h, blocked)
        if not r2.found:
            problems.append(f"human {i} cannot reach safe zone")
    return problems


# --------------------------------------------------------------- generation
def _try_generate(spec: LevelSpec, attempt: int) -> LevelData | None:
    rng = random.Random(spec.seed * 1000 + attempt * 7919)
    w = h = spec.size
    sx, sy = _safe_rect(spec.safe_pos, w, h)
    safe_cells = [(sx + dx, sy + dy) for dy in range(3) for dx in range(3)]
    robot_start = (sx + 1, sy + 1)
    # keep the safe zone and a 1-cell ring around it free
    buffer = {(x, y) for x in range(sx - 1, sx + 4) for y in range(sy - 1, sy + 4)}
    obstacles: dict[Cell, str] = {}

    # 1) barrier walls with gaps ------------------------------------------
    for _ in range(spec.barriers):
        vertical = rng.random() < 0.5
        c = rng.randint(3, spec.size - 4)
        a = rng.randint(0, spec.size // 4)
        b = rng.randint(spec.size - 1 - spec.size // 4, spec.size - 1)
        cells = list(range(a, b + 1))
        n_gaps = rng.randint(1, 2)
        for _g in range(n_gaps):
            gw = rng.randint(1, 2)
            gs = rng.randint(a + 1, max(a + 1, b - gw))
            for k in range(gs, gs + gw):
                if k in cells:
                    cells.remove(k)
        for k in cells:
            cell = (c, k) if vertical else (k, c)
            if cell not in buffer:
                obstacles[cell] = KIND_WALL

    # 2) buildings ----------------------------------------------------------
    placed = 0
    for _ in range(400):
        if placed >= spec.buildings:
            break
        bw, bh = rng.randint(2, 4), rng.randint(2, 3)
        if rng.random() < 0.5:
            bw, bh = bh, bw
        x0 = rng.randint(0, w - bw)
        y0 = rng.randint(0, h - bh)
        cells = [(x0 + i, y0 + j) for i in range(bw) for j in range(bh)]
        ring = {(x, y) for x in range(x0 - 1, x0 + bw + 1) for y in range(y0 - 1, y0 + bh + 1)}
        if any(c in buffer for c in cells):
            continue
        if any(c in obstacles and obstacles[c] == KIND_BUILDING for c in ring):
            continue
        if any(c in obstacles for c in cells):
            continue
        for c in cells:
            obstacles[c] = KIND_BUILDING
        placed += 1
    if placed < spec.buildings * 0.7:
        return None

    # 3) rubble --------------------------------------------------------------
    tries = 0
    count = 0
    while count < spec.rubble and tries < 500:
        tries += 1
        c = (rng.randint(0, w - 1), rng.randint(0, h - 1))
        if c in obstacles or c in buffer:
            continue
        obstacles[c] = KIND_RUBBLE
        count += 1

    # 4) seal unreachable pockets (they would be wasted / unsafe) -------------
    dist = _bfs([robot_start], w, h, obstacles)
    for x in range(w):
        for y in range(h):
            if (x, y) not in obstacles and (x, y) not in dist:
                obstacles[(x, y)] = KIND_RUBBLE
    if len(dist) < 0.5 * w * h:
        return None

    # 5) humans ---------------------------------------------------------------
    back = _bfs(safe_cells, w, h, obstacles)      # distance human -> safe zone
    cand = [c for c in dist if c not in safe_cells
            and spec.min_dist <= back.get(c, 10 ** 9) <= spec.max_dist]
    rng.shuffle(cand)

    def detour(c: Cell) -> int:
        return back[c] - min(manhattan(c, s) for s in safe_cells)

    humans: list[Cell] = []

    def far_enough(c: Cell) -> bool:
        return all(manhattan(c, o) >= 4 for o in humans)

    for c in [c for c in cand if detour(c) >= 2]:
        if len(humans) >= spec.detours:
            break
        if far_enough(c):
            humans.append(c)
    if len(humans) < spec.detours:
        return None
    for c in cand:
        if len(humans) >= spec.humans:
            break
        if c not in humans and far_enough(c):
            humans.append(c)
    if len(humans) < spec.humans:
        return None
    rng.shuffle(humans)

    # 6) timer feasibility: the AI at NORMAL speed must have time to spare ----
    total_moves = 2 * sum(back[c] for c in humans)
    if total_moves > spec.time_limit * MOVE_BUDGET_RATIO / NORMAL_STEP_SECONDS:
        return None

    level = LevelData(
        number=spec.number, name=spec.name, difficulty=spec.difficulty,
        description=spec.description, width=w, height=h, time_limit=spec.time_limit,
        obstacles=dict(obstacles), safe_cells=tuple(safe_cells),
        robot_start=robot_start, humans=tuple(humans),
    )
    if validate_level(level):             # final A* proof of solvability
        return None
    return level


def _build(spec: LevelSpec) -> LevelData:
    for attempt in range(2000):
        level = _try_generate(spec, attempt)
        if level is not None:
            return level
    raise RuntimeError(f"Could not generate a solvable map for level {spec.number}")


@lru_cache(maxsize=None)
def get_level(number: int) -> LevelData:
    """Return the validated level ``number`` (1-9)."""
    for spec in SPECS:
        if spec.number == number:
            return _build(spec)
    raise ValueError(f"Invalid level: {number!r} (valid levels: 1-9)")


def all_levels() -> list[LevelData]:
    return [get_level(s.number) for s in SPECS]


def difficulty_of(number: int) -> str:
    for name, nums in DIFFICULTIES.items():
        if number in nums:
            return name
    raise ValueError(f"Invalid level: {number!r}")
