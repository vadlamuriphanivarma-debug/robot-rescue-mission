"""Human victim agent."""
from __future__ import annotations

import mesa

WAITING = "WAITING"
RESCUED = "RESCUED"      # picked up, currently carried by the robot
DELIVERED = "DELIVERED"  # brought to the safe zone


class VictimAgent(mesa.Agent):
    def __init__(self, model, vid: int) -> None:
        super().__init__(model)
        self.vid = vid                # unique, human readable id (1, 2, 3 ...)
        self.status = WAITING

    def __repr__(self) -> str:
        return f"Human#{self.vid}({self.status}@{self.pos})"
