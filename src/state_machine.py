from dataclasses import dataclass
from enum import Enum, auto

from .config import GESTURE_HOLD_SECONDS, SUIT_SELECT_HOLD_SECONDS, TRANSFORM_SECONDS


class DemoState(Enum):
    IDLE = auto()
    TRANSFORMING = auto()
    GYULMAN = auto()


@dataclass
class DemoStateMachine:
    state: DemoState = DemoState.IDLE
    gesture_hold: float = 0.0
    transform_elapsed: float = 0.0
    selected_suit: int = 1
    pending_suit: int = 0
    selection_hold: float = 0.0

    def update(
        self,
        transform_gesture: bool,
        selection_gesture: int | None,
        reset_requested: bool,
        dt: float,
    ) -> DemoState:
        if reset_requested:
            self.state = DemoState.IDLE
            self.gesture_hold = 0.0
            self.transform_elapsed = 0.0
            self.pending_suit = 0
            self.selection_hold = 0.0
            return self.state

        if self.state == DemoState.IDLE:
            if selection_gesture in (1, 2, 3):
                if self.pending_suit == selection_gesture:
                    self.selection_hold += dt
                else:
                    self.pending_suit = selection_gesture
                    self.selection_hold = 0.0
                if self.selection_hold >= SUIT_SELECT_HOLD_SECONDS:
                    self.selected_suit = selection_gesture
            else:
                self.pending_suit = 0
                self.selection_hold = 0.0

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

    def select_suit(self, suit_id: int):
        if self.state == DemoState.IDLE and suit_id in (1, 2, 3):
            self.selected_suit = suit_id
