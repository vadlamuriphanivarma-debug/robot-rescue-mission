"""Score system."""
from __future__ import annotations

RESCUE_POINTS = 100          # human picked up
DELIVERY_POINTS = 100        # human delivered to the safe zone
EFFICIENCY_MAX = 50          # bonus for a leg that follows the optimal A* route
EXTRA_MOVE_PENALTY = 5       # every move beyond the optimum costs this much bonus
INVALID_MOVE_PENALTY = 5     # blocked / invalid move
TIME_BONUS_PER_SECOND = 2    # per remaining second when the mission is completed


class ScoreKeeper:
    def __init__(self) -> None:
        self.score = 0
        self.rescue_points = 0
        self.delivery_points = 0
        self.efficiency_points = 0
        self.time_bonus = 0
        self.penalties = 0

    def _add(self, points: int) -> None:
        self.score = max(0, self.score + points)

    def pickup(self) -> int:
        self.rescue_points += RESCUE_POINTS
        self._add(RESCUE_POINTS)
        return RESCUE_POINTS

    def delivery(self) -> int:
        self.delivery_points += DELIVERY_POINTS
        self._add(DELIVERY_POINTS)
        return DELIVERY_POINTS

    def efficiency(self, actual_moves: int, optimal_moves: int) -> int:
        extra = max(0, actual_moves - optimal_moves)
        bonus = max(0, EFFICIENCY_MAX - EXTRA_MOVE_PENALTY * extra)
        self.efficiency_points += bonus
        self._add(bonus)
        return bonus

    def invalid_move(self) -> int:
        self.penalties += INVALID_MOVE_PENALTY
        self._add(-INVALID_MOVE_PENALTY)
        return INVALID_MOVE_PENALTY

    def finish_bonus(self, seconds_left: int) -> int:
        bonus = max(0, int(seconds_left)) * TIME_BONUS_PER_SECOND
        self.time_bonus += bonus
        self._add(bonus)
        return bonus
