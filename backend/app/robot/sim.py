"""Virtual robot. Every value it reports is simulated and labelled as such.
Time advances from the monotonic clock on each read, so no background thread."""
from __future__ import annotations
import time
from .. import libmap
from .hal import RobotDriver

SPEED_CELLS_S = 2.0


class Simulator(RobotDriver):
    mode = "simulation"

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.reset()

    def reset(self) -> None:
        h = libmap.load().data["home"]
        self.pos = (h["floor"], h["x"], h["y"])
        self.path: list = []
        self.target = None
        self.battery = 100.0
        self.estopped = False
        self.obstacles: set = set()
        self.accessible = False
        self.state = "idle"
        self.stats = {"missions": 0, "completed": 0, "cells": 0, "replans": 0, "blocked": 0, "estops": 0}
        self._t = self.clock()
        self._carry = 0.0

    def _advance(self) -> None:
        now = self.clock()
        self._carry += (now - self._t) * SPEED_CELLS_S
        self._t = now
        while self._carry >= 1 and self.path and not self.estopped and self.battery > 0:
            if self.path[0] in self.obstacles and not self._replan():
                break
            self.pos = self.path.pop(0)
            self._carry -= 1
            self.battery = max(0.0, self.battery - 0.1)
            self.stats["cells"] += 1
            if not self.path:
                self.state = "arrived"
                self.stats["completed"] += 1
        if not self.path or self.state != "moving":
            self._carry = 0.0

    def _replan(self) -> bool:
        try:
            self.path = libmap.load().path(self.pos, self.path[-1], self.accessible, frozenset(self.obstacles))[1:]
            self.stats["replans"] += 1
            return True
        except libmap.RouteError:
            self.state = "blocked"
            self.stats["blocked"] += 1
            return False

    def goto(self, section_code: str, accessible: bool = False) -> dict:
        self._advance()
        if self.estopped:
            return {**self.status(), "accepted": False, "reason": "emergency stop active"}
        m = libmap.load()
        self.accessible = accessible
        try:
            path = m.path(self.pos, m.point(section_code), accessible, frozenset(self.obstacles))
        except libmap.RouteError as e:
            self.state = "blocked"
            self.stats["blocked"] += 1
            return {**self.status(), "accepted": False, "reason": str(e)}
        self.stats["missions"] += 1
        self.target, self.path = section_code.upper(), path[1:]
        self.state = "moving" if self.path else "arrived"
        if not self.path:
            self.stats["completed"] += 1
        self._carry = 0.0
        return {**self.status(), "accepted": True}

    def stop(self) -> dict:
        self._advance()
        self.path, self.target, self.state = [], None, "idle"
        return self.status()

    def estop(self) -> dict:
        self._advance()
        self.estopped, self.path, self.state = True, [], "emergency_stop"
        self.stats["estops"] += 1
        return self.status()

    def estop_reset(self) -> dict:
        self.estopped, self.state, self.target = False, "idle", None
        self._t = self.clock()
        return self.status()

    def set_obstacle(self, floor: int, x: int, y: int, present: bool = True) -> dict:
        self._advance()
        (self.obstacles.add if present else self.obstacles.discard)((floor, x, y))
        return self.status()

    def status(self) -> dict:
        self._advance()
        cell = lambda c: {"floor": c[0], "x": c[1], "y": c[2]}
        return {"mode": self.mode, "simulated": True, "physical_motion": False, "state": self.state,
                "moving": self.state == "moving", "battery_percent": round(self.battery, 1),
                "battery_is_simulated": True, "position": cell(self.pos), "target": self.target,
                "route": [cell(c) for c in self.path], "obstacles": [cell(c) for c in sorted(self.obstacles)],
                "obstacle_ahead": bool(self.path and self.path[0] in self.obstacles),
                "emergency_stop": self.estopped, "stats": dict(self.stats)}


simulator = Simulator()
