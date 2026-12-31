"""Countdown timer driven by explicit ``tick(dt)`` calls (testable, pausable)."""
from __future__ import annotations

import math


class GameTimer:
    def __init__(self, limit_seconds: float) -> None:
        self.limit = float(limit_seconds)
        self.remaining = float(limit_seconds)
        self.running = False

    def start(self) -> None:
        self.running = True

    def stop(self) -> None:
        self.running = False

    def reset(self) -> None:
        self.remaining = self.limit
        self.running = False

    def tick(self, dt: float) -> None:
        if self.running and dt > 0:
            self.remaining = max(0.0, self.remaining - dt)

    @property
    def expired(self) -> bool:
        return self.remaining <= 0.0

    @property
    def seconds_left(self) -> int:
        """Whole seconds shown on the clock (rounded up)."""
        return int(math.ceil(self.remaining - 1e-9))

    @property
    def text(self) -> str:
        s = self.seconds_left
        return f"{s // 60:02d}:{s % 60:02d}"
