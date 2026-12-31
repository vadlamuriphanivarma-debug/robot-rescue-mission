"""Static environment agents: obstacles and the safe zone."""
from __future__ import annotations

import mesa

KIND_WALL = "wall"          # barrier segments of a wall line
KIND_BUILDING = "building"  # collapsed / damaged buildings
KIND_RUBBLE = "rubble"      # small debris piles


class ObstacleAgent(mesa.Agent):
    """Impassable cell (wall, building or rubble)."""

    def __init__(self, model, kind: str = KIND_BUILDING) -> None:
        super().__init__(model)
        self.kind = kind


class SafeZoneAgent(mesa.Agent):
    """One cell of the safe zone (delivery area)."""

    def __init__(self, model) -> None:
        super().__init__(model)
