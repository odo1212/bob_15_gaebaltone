from dataclasses import dataclass
from typing import Optional

import cv2

from .config import GAME_SELECT_HOLD_SECONDS

DARK = (20, 28, 36)
WHITE = (245, 245, 245)
ORANGE = (45, 155, 255)
IDLE_BORDER = (120, 120, 120)


@dataclass
class GameSelector:
    selected: Optional[str] = None
    hover_target: Optional[str] = None
    hover_elapsed: float = 0.0

    def reset(self):
        self.selected = None
        self.hover_target = None
        self.hover_elapsed = 0.0

    @staticmethod
    def card_rects(frame_shape):
        height, width = frame_shape[:2]
        card_w = min(260, width // 2 - 40)
        card_h = min(300, height - 220)
        top = (height - card_h) // 2
        gap = 40
        total_w = card_w * 2 + gap
        left_x = (width - total_w) // 2
        right_x = left_x + card_w + gap
        return {
            "gyul": (left_x, top, left_x + card_w, top + card_h),
            "trash": (right_x, top, right_x + card_w, top + card_h),
        }

    def update(self, dt, points, frame_shape):
        if self.selected is not None:
            return

        hand = points.get("left_wrist")
        target = None
        if hand is not None:
            hx, hy = hand
            for key, (x1, y1, x2, y2) in self.card_rects(frame_shape).items():
                if x1 <= hx <= x2 and y1 <= hy <= y2:
                    target = key
                    break

        if target is not None and target == self.hover_target:
            self.hover_elapsed += dt
        else:
            self.hover_target = target
            self.hover_elapsed = 0.0

        if target is not None and self.hover_elapsed >= GAME_SELECT_HOLD_SECONDS:
            self.selected = target


def draw_game_select(frame, selector, points):
    height, width = frame.shape[:2]
    cv2.putText(
        frame, "SUIT READY! Hold LEFT hand over a game", (max(18, width // 2 - 260), 40),
        cv2.FONT_HERSHEY_SIMPLEX, 0.62, WHITE, 2, cv2.LINE_AA,
    )

    cards = [
        ("gyul", "GYUL CATCH", "Catch falling gyul"),
        ("trash", "TRASH SLASH", "Slice the villains' trash"),
    ]
    rects = selector.card_rects(frame.shape)
    for key, title, subtitle in cards:
        x1, y1, x2, y2 = rects[key]
        is_hover = selector.hover_target == key
        color = ORANGE if is_hover else IDLE_BORDER
        cv2.rectangle(frame, (x1, y1), (x2, y2), DARK, -1)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        cv2.putText(frame, title, (x1 + 16, y1 + 48), cv2.FONT_HERSHEY_SIMPLEX, 0.72, color, 2, cv2.LINE_AA)
        cv2.putText(frame, subtitle, (x1 + 16, y1 + 80), cv2.FONT_HERSHEY_SIMPLEX, 0.46, WHITE, 1, cv2.LINE_AA)

        if is_hover:
            progress = min(1.0, selector.hover_elapsed / GAME_SELECT_HOLD_SECONDS)
            bar_y = y2 - 30
            cv2.rectangle(frame, (x1 + 14, bar_y), (x2 - 14, bar_y + 14), (60, 60, 60), -1)
            filled_x = x1 + 14 + int((x2 - x1 - 28) * progress)
            cv2.rectangle(frame, (x1 + 14, bar_y), (filled_x, bar_y + 14), color, -1)
            cv2.putText(
                frame, f"{progress * 100:.0f}%", (x1 + 16, bar_y - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA,
            )

    hand = points.get("left_wrist")
    if hand is not None:
        cv2.circle(frame, hand, 18, ORANGE, 3, cv2.LINE_AA)
        cv2.circle(frame, hand, 4, ORANGE, -1, cv2.LINE_AA)
