"""Hardware abstraction: the same interface for the simulator and the ESP32 link."""
from __future__ import annotations
from abc import ABC, abstractmethod


class RobotDriver(ABC):
    mode: str

    @abstractmethod
    def status(self) -> dict: ...

    @abstractmethod
    def stop(self) -> dict: ...

    @abstractmethod
    def estop(self) -> dict: ...
