"""Goal-based decision making for the rescue robot."""
from __future__ import annotations

from dataclasses import dataclass, field

from ai.astar import AStarResult, manhattan
from ai.path_planner import PathPlanner

OBJ_RESCUE = "RESCUE"
OBJ_RETURN = "RETURN"
OBJ_DONE = "DONE"


@dataclass
class Candidate:
    victim_id: int
    pos: tuple[int, int]
    manhattan: int
    path_cost: int | None        # None -> unreachable
    nodes_explored: int = 0


@dataclass
class Decision:
    victim: object | None = None
    result: AStarResult | None = None
    candidates: list[Candidate] = field(default_factory=list)
    message: str = ""


class DecisionEngine:
    """Chooses the next goal from what the robot perceives."""

    def __init__(self, planner: PathPlanner) -> None:
        self.planner = planner

    @staticmethod
    def objective(model) -> str:
        """Goal-based rule: carrying -> go home, otherwise find a human."""
        if model.robot.carrying is not None:
            return OBJ_RETURN
        if model.all_delivered():
            return OBJ_DONE
        return OBJ_RESCUE

    def choose_nearest_human(self, model) -> Decision:
        """Run A* to every WAITING human and take the cheapest reachable one."""
        percept = model.robot.sense()
        start = percept["position"]
        decision = Decision()
        best = None
        for victim in percept["waiting_victims"]:
            res = self.planner.plan_to_human(start, victim)
            cand = Candidate(victim.vid, victim.pos, manhattan(start, victim.pos),
                             res.cost if res.found else None, res.nodes_explored)
            decision.candidates.append(cand)
            if res.found:
                key = (res.cost, victim.vid)
                if best is None or key < (best[0], best[1]):
                    best = (res.cost, victim.vid, victim, res)
        if best is None:
            decision.message = "No reachable human found"
            return decision
        decision.victim = best[2]
        decision.result = best[3]
        decision.message = f"Nearest reachable: HUMAN #{best[1]}"
        return decision
