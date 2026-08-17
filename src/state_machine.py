from dataclasses import dataclass
from enum import Enum, auto

from .config import GESTURE_HOLD_SECONDS, TRANSFORM_SECONDS


class DemoState(Enum):
    IDLE = auto()
    TRANSFORMING = auto()
    GYULMAN = auto()


@dataclass
class DemoStateMachine:
    state: DemoState = DemoState.IDLE
    gesture_hold: float = 0.0
    transform_elapsed: float = 0.0

    def update(self, transform_gesture: bool, reset_requested: bool, dt: float) -> DemoState:
        if reset_requested:
            self.state = DemoState.IDLE
            self.gesture_hold = 0.0
            self.transform_elapsed = 0.0
            return self.state

        if self.state == DemoState.IDLE:
            self.gesture_hold = self.gesture_hold + dt if transform_gesture else 0.0
            if self.gesture_hold >= GESTURE_HOLD_SECONDS:
                self.state = DemoState.TRANSFORMING
                self.transform_elapsed = 0.0
                self.gesture_hold = 0.0
        elif self.state == DemoState.TRANSFORMING:
            self.transform_elapsed += dt
            if self.transform_elapsed >= TRANSFORM_SECONDS:
                self.state = DemoState.GYULMAN
        return self.state
