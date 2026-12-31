"""Hand-written A* search for a 4-connected grid.

No third-party shortest-path routine is used.  The implementation keeps the
classic data structures explicitly:

* OPEN   - a priority queue (binary heap) of frontier nodes ordered by f = g + h
* CLOSED - the set of nodes that were already expanded
* g-cost - cheapest known cost from the start to a node
* h-cost - Manhattan-distance heuristic to the (nearest) goal
* parent - dictionary used to reconstruct the final path

Conventions
-----------
* Cells are ``(x, y)`` tuples, ``y`` grows upwards.
* Movement is Up / Down / Left / Right only, every step costs 1.
* ``path`` contains the start AND the goal cell, therefore
  ``cost == len(path) - 1`` (the number of moves).
* ``nodes_explored`` is the size of the CLOSED set, i.e. the number of nodes
  that were really expanded.
"""
from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass, field
from typing import Callable, Iterable

Cell = tuple[int, int]

# Up, Down, Left, Right  (no diagonals)
DIRECTIONS: tuple[Cell, ...] = ((0, 1), (0, -1), (-1, 0), (1, 0))


def manhattan(a: Cell, b: Cell) -> int:
    """Manhattan distance  |x1-x2| + |y1-y2|."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


@dataclass
class SearchEvent:
    """One step of the search, recorded so the UI can replay it."""

    kind: str          # "open"  -> node pushed to OPEN,  "close" -> node expanded
    node: Cell
    g: int
    h: int

    @property
    def f(self) -> int:
        return self.g + self.h


@dataclass
class AStarResult:
    found: bool
    path: list[Cell] = field(default_factory=list)
    cost: int = 0
    nodes_explored: int = 0
    events: list[SearchEvent] = field(default_factory=list)
    closed_order: list[Cell] = field(default_factory=list)
    open_remaining: list[Cell] = field(default_factory=list)
    start: Cell | None = None
    goal: Cell | None = None
    reason: str = ""

    @property
    def path_length(self) -> int:
        """Number of moves along the path."""
        return max(0, len(self.path) - 1)

    def summary(self) -> str:
        if not self.found:
            return f"NO PATH ({self.reason})"
        return (f"path={self.path_length} moves, cost={self.cost}, "
                f"explored={self.nodes_explored}")


def neighbors(node: Cell, width: int, height: int,
              is_blocked: Callable[[Cell], bool]) -> list[Cell]:
    """Neighbour generation with boundary + obstacle checking."""
    result: list[Cell] = []
    for dx, dy in DIRECTIONS:
        nx, ny = node[0] + dx, node[1] + dy
        if not (0 <= nx < width and 0 <= ny < height):   # boundary check
            continue
        if is_blocked((nx, ny)):                          # obstacle check
            continue
        result.append((nx, ny))
    return result


def _as_goal_list(goal) -> list[Cell]:
    if (isinstance(goal, tuple) and len(goal) == 2
            and all(isinstance(v, int) for v in goal)):
        return [goal]
    return [tuple(g) for g in goal]


def astar(start: Cell, goal: Cell | Iterable[Cell], width: int, height: int,
          is_blocked: Callable[[Cell], bool]) -> AStarResult:
    """Run A* from ``start`` to ``goal``.

    ``goal`` may be one cell or several cells (e.g. a multi-cell safe zone).
    With several goals the heuristic is the Manhattan distance to the NEAREST
    goal, which is still admissible and consistent, so the cheapest goal is
    found.
    """
    result = AStarResult(found=False, start=start, goal=None)
    goals = _as_goal_list(goal)

    if not goals:
        result.reason = "no goal given"
        return result
    if not (0 <= start[0] < width and 0 <= start[1] < height):
        result.reason = "start outside grid"
        return result
    if is_blocked(start):
        result.reason = "start is blocked"
        return result
    goals = [g for g in goals
             if 0 <= g[0] < width and 0 <= g[1] < height and not is_blocked(g)]
    if not goals:
        result.reason = "goal is blocked or outside grid"
        return result
    goal_set = set(goals)

    def h(n: Cell) -> int:
        return min(manhattan(n, g) for g in goals)

    counter = itertools.count()              # tie-breaker -> deterministic order
    g_cost: dict[Cell, int] = {start: 0}     # g-cost
    parent: dict[Cell, Cell | None] = {start: None}
    open_heap: list[tuple[int, int, int, Cell]] = []   # (f, h, order, node)
    open_set: set[Cell] = {start}            # OPEN membership
    closed: set[Cell] = set()                # CLOSED

    h0 = h(start)
    heapq.heappush(open_heap, (h0, h0, next(counter), start))
    result.events.append(SearchEvent("open", start, 0, h0))

    while open_heap:
        f, hn, _, current = heapq.heappop(open_heap)
        if current in closed:                # stale heap entry
            continue
        open_set.discard(current)
        closed.add(current)
        result.closed_order.append(current)
        result.events.append(SearchEvent("close", current, g_cost[current], hn))

        if current in goal_set:              # goal test on expansion -> optimal
            path = _reconstruct(parent, current)
            result.found = True
            result.path = path
            result.cost = g_cost[current]
            result.goal = current
            result.nodes_explored = len(closed)
            result.open_remaining = sorted(open_set)
            return result

        for nb in neighbors(current, width, height, is_blocked):
            if nb in closed:
                continue
            tentative = g_cost[current] + 1
            if tentative < g_cost.get(nb, 10 ** 9):
                g_cost[nb] = tentative
                parent[nb] = current
                hh = h(nb)
                heapq.heappush(open_heap, (tentative + hh, hh, next(counter), nb))
                open_set.add(nb)
                result.events.append(SearchEvent("open", nb, tentative, hh))

    result.nodes_explored = len(closed)
    result.open_remaining = []
    result.reason = "goal unreachable (OPEN list exhausted)"
    return result


def _reconstruct(parent: dict[Cell, Cell | None], node: Cell) -> list[Cell]:
    """Path reconstruction by following parent pointers."""
    path: list[Cell] = []
    cur: Cell | None = node
    while cur is not None:
        path.append(cur)
        cur = parent[cur]
    path.reverse()
    return path
