"""Bridges the Mesa environment and the A* algorithm."""
from __future__ import annotations

from ai.astar import AStarResult, Cell, astar


class PathPlanner:
    """Plans routes on the grid of a :class:`RescueModel`."""

    def __init__(self, model) -> None:
        self.model = model

    def _blocked(self, cell: Cell) -> bool:
        return not self.model.is_walkable(cell)

    def plan(self, start: Cell, goal) -> AStarResult:
        """A* from ``start`` to one cell or a list of cells."""
        try:
            return astar(start, goal, self.model.width, self.model.height, self._blocked)
        except Exception as exc:  # defensive: the game must never crash
            return AStarResult(found=False, start=start, reason=f"planner error: {exc}")

    def plan_to_human(self, start: Cell, victim) -> AStarResult:
        if victim is None or victim.pos is None:
            return AStarResult(found=False, start=start, reason="invalid target")
        return self.plan(start, victim.pos)

    def plan_to_safe_zone(self, start: Cell) -> AStarResult:
        return self.plan(start, self.model.safe_cells)
