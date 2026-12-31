"""Mesa model holding the rescue environment."""
from __future__ import annotations

import mesa
from mesa.space import MultiGrid

from game.levels import LevelData
from model.obstacle_agent import ObstacleAgent, SafeZoneAgent
from model.robot_agent import RobotAgent
from model.victim_agent import DELIVERED, WAITING, VictimAgent

Cell = tuple[int, int]


class RescueModel(mesa.Model):
    """Grid world with a robot, victims, obstacles and a safe zone."""

    def __init__(self, level: LevelData) -> None:
        super().__init__()
        self.level = level
        self.width = level.width
        self.height = level.height
        self.grid = MultiGrid(self.width, self.height, torus=False)

        self.obstacles: dict[Cell, ObstacleAgent] = {}
        self.safe_cells: list[Cell] = list(level.safe_cells)
        self.safe_agents: dict[Cell, SafeZoneAgent] = {}
        self.victims: list[VictimAgent] = []

        for cell, kind in level.obstacles.items():
            agent = ObstacleAgent(self, kind)
            self.grid.place_agent(agent, cell)
            self.obstacles[cell] = agent
        for cell in self.safe_cells:
            agent = SafeZoneAgent(self)
            self.grid.place_agent(agent, cell)
            self.safe_agents[cell] = agent
        for i, cell in enumerate(level.humans, start=1):
            victim = VictimAgent(self, i)
            self.grid.place_agent(victim, cell)
            self.victims.append(victim)
        self.robot = RobotAgent(self)
        self.grid.place_agent(self.robot, level.robot_start)

    # ------------------------------------------------------------ queries
    def in_bounds(self, cell: Cell) -> bool:
        return 0 <= cell[0] < self.width and 0 <= cell[1] < self.height

    def is_walkable(self, cell: Cell) -> bool:
        return self.in_bounds(cell) and cell not in self.obstacles

    def is_safe_cell(self, cell: Cell) -> bool:
        return cell in self.safe_agents

    def victim_at(self, cell: Cell, status: str = WAITING) -> VictimAgent | None:
        for v in self.victims:
            if v.pos == cell and v.status == status:
                return v
        return None

    def waiting_victims(self) -> list[VictimAgent]:
        return [v for v in self.victims if v.status == WAITING]

    def delivered_count(self) -> int:
        return sum(1 for v in self.victims if v.status == DELIVERED)

    def all_delivered(self) -> bool:
        return all(v.status == DELIVERED for v in self.victims)

    # --------------------------------------------------------- simulation
    def step(self) -> None:
        """One Mesa tick: every robot executes its next planned move."""
        self.agents_by_type[RobotAgent].do("step")
