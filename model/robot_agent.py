"""The rescue robot (Mesa agent)."""
from __future__ import annotations

import mesa

from model.victim_agent import DELIVERED, RESCUED, WAITING, VictimAgent

Cell = tuple[int, int]


class RobotAgent(mesa.Agent):
    """Goal-based rescue robot.

    * ``sense()``  - perception of the environment
    * ``move_to`` / ``move_by`` - actuator: move exactly ONE adjacent cell
    * ``step()``   - Mesa step: follow the next cell of the planned ``route``
    """

    def __init__(self, model) -> None:
        super().__init__(model)
        self.carrying: VictimAgent | None = None
        self.route: list[Cell] = []       # remaining cells to visit (excl. current)
        self.moves_made = 0
        self.last_move_ok = True

    # ---------------------------------------------------------- perception
    def sense(self) -> dict:
        model = self.model
        return {
            "position": self.pos,
            "carrying": self.carrying,
            "waiting_victims": [v for v in model.victims if v.status == WAITING],
            "obstacles": set(model.obstacles),
            "safe_cells": list(model.safe_cells),
            "grid_size": (model.width, model.height),
        }

    # ------------------------------------------------------------ actuators
    def can_move_to(self, cell: Cell) -> tuple[bool, str]:
        x, y = cell
        if not (0 <= x < self.model.width and 0 <= y < self.model.height):
            return False, "Movement blocked: outside the grid"
        if cell in self.model.obstacles:
            kind = self.model.obstacles[cell].kind
            return False, f"Movement blocked by obstacle ({kind})"
        if abs(x - self.pos[0]) + abs(y - self.pos[1]) != 1:
            return False, "Movement blocked: only one adjacent cell per move"
        return True, "ok"

    def move_to(self, cell: Cell) -> tuple[bool, str]:
        ok, msg = self.can_move_to(cell)
        self.last_move_ok = ok
        if not ok:
            return False, msg
        self.model.grid.move_agent(self, cell)
        if self.carrying is not None:                 # the rescued human travels along
            self.model.grid.move_agent(self.carrying, cell)
        self.moves_made += 1
        return True, "ok"

    def move_by(self, dx: int, dy: int) -> tuple[bool, str]:
        return self.move_to((self.pos[0] + dx, self.pos[1] + dy))

    def pick_up(self, victim: VictimAgent) -> bool:
        if self.carrying is not None or victim.status != WAITING or victim.pos != self.pos:
            return False
        victim.status = RESCUED
        self.carrying = victim
        return True

    def drop_off(self) -> VictimAgent | None:
        victim = self.carrying
        if victim is None:
            return None
        victim.status = DELIVERED
        self.carrying = None
        return victim

    # --------------------------------------------------------- Mesa step
    def step(self) -> None:
        """Advance exactly one cell along the planned route."""
        if not self.route:
            return
        nxt = self.route[0]
        ok, _ = self.move_to(nxt)
        if ok:
            self.route.pop(0)
        else:                                          # route became invalid
            self.route.clear()
