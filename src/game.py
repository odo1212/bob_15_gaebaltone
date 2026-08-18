from dataclasses import dataclass
from enum import Enum, auto
from math import hypot
import random

import cv2


class GameState(Enum):
    READY = auto()
    PLAYING = auto()
    GAME_OVER = auto()


@dataclass
class FallingItem:
    x: float
    y: float
    speed: float
    radius: int
    is_bomb: bool


class GyulCatchGame:
    DURATION_SECONDS = 30.0
    SPAWN_INTERVAL = 0.55

    def __init__(self):
        self.random = random.Random()
        self.state = GameState.READY
        self.score = 0
        self.time_left = self.DURATION_SECONDS
        self.spawn_elapsed = 0.0
        self.items: list[FallingItem] = []
        self.last_result = ""
        self.message_elapsed = 0.0

    def reset(self):
        self.state = GameState.READY
        self.score = 0
        self.time_left = self.DURATION_SECONDS
        self.spawn_elapsed = 0.0
        self.items.clear()
        self.last_result = ""
        self.message_elapsed = 0.0

    def start(self):
        self.reset()
        self.state = GameState.PLAYING

    def update(self, dt, frame_shape, points, start_requested=False):
        if start_requested and self.state in (GameState.READY, GameState.GAME_OVER):
            self.start()

        if self.state != GameState.PLAYING:
            return

        height, width = frame_shape[:2]
        self.time_left = max(0.0, self.time_left - dt)
        self.spawn_elapsed += dt
        self.message_elapsed = max(0.0, self.message_elapsed - dt)

        while self.spawn_elapsed >= self.SPAWN_INTERVAL:
            self.spawn_elapsed -= self.SPAWN_INTERVAL
            self._spawn_item(width)

        hands = [
            point
            for name in ("left_wrist", "right_wrist")
            if (point := points.get(name)) is not None
        ]
        remaining = []
        for item in self.items:
            item.y += item.speed * dt
            caught = any(hypot(item.x - hand[0], item.y - hand[1]) <= item.radius + 34 for hand in hands)
            if caught:
                if item.is_bomb:
                    self.score = max(0, self.score - 2)
                    self.last_result = "BOMB  -2"
                else:
                    self.score += 1
                    self.last_result = "GYUL  +1"
                self.message_elapsed = 0.65
            elif item.y - item.radius <= height:
                remaining.append(item)
        self.items = remaining

        if self.time_left <= 0.0:
            self.state = GameState.GAME_OVER
            self.items.clear()

    def _spawn_item(self, width):
        radius = self.random.randint(22, 30)
        margin = radius + 12
        self.items.append(
            FallingItem(
                x=self.random.randint(margin, max(margin, width - margin)),
                y=-radius,
                speed=self.random.uniform(145.0, 235.0),
                radius=radius,
                is_bomb=self.random.random() < 0.20,
            )
        )

    def draw(self, frame, points):
        for item in self.items:
            if item.is_bomb:
                self._draw_bomb(frame, item)
            else:
                self._draw_gyul(frame, item)

        for name in ("left_wrist", "right_wrist"):
            if name in points and self.state == GameState.PLAYING:
                cv2.circle(frame, points[name], 35, (70, 235, 255), 3, cv2.LINE_AA)

        height, width = frame.shape[:2]
        panel_x = max(10, width - 270)
        cv2.rectangle(frame, (panel_x, 14), (width - 14, 112), (24, 34, 45), -1)
        cv2.rectangle(frame, (panel_x, 14), (width - 14, 112), (70, 220, 255), 2)
        cv2.putText(frame, f"SCORE  {self.score}", (panel_x + 14, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (70, 220, 255), 2, cv2.LINE_AA)
        cv2.putText(frame, f"TIME   {self.time_left:04.1f}", (panel_x + 14, 82), cv2.FONT_HERSHEY_SIMPLEX, 0.70, (245, 245, 245), 2, cv2.LINE_AA)

        if self.state == GameState.READY:
            self._draw_center_message(frame, "PRESS G TO START", "Catch gyul with your hands")
        elif self.state == GameState.GAME_OVER:
            self._draw_center_message(frame, f"TIME UP!  SCORE {self.score}", "Press G to play again")
        elif self.message_elapsed > 0.0:
            color = (70, 220, 255) if self.last_result.startswith("GYUL") else (50, 70, 240)
            cv2.putText(frame, self.last_result, (max(18, width // 2 - 75), 160), cv2.FONT_HERSHEY_SIMPLEX, 0.85, color, 3, cv2.LINE_AA)

    @staticmethod
    def _draw_gyul(frame, item):
        center = (int(item.x), int(item.y))
        cv2.circle(frame, center, item.radius, (35, 145, 255), -1, cv2.LINE_AA)
        cv2.circle(frame, center, item.radius, (25, 90, 190), 3, cv2.LINE_AA)
        cv2.ellipse(
            frame,
            (center[0] + 7, center[1] - item.radius + 2),
            (10, 5),
            -25,
            0,
            360,
            (55, 175, 75),
            -1,
            cv2.LINE_AA,
        )

    @staticmethod
    def _draw_bomb(frame, item):
        center = (int(item.x), int(item.y))
        cv2.circle(frame, center, item.radius, (35, 35, 45), -1, cv2.LINE_AA)
        cv2.circle(frame, center, item.radius, (45, 65, 225), 3, cv2.LINE_AA)
        cv2.line(
            frame,
            (center[0] + item.radius // 2, center[1] - item.radius // 2),
            (center[0] + item.radius, center[1] - item.radius),
            (70, 160, 255),
            4,
            cv2.LINE_AA,
        )
        cv2.putText(frame, "X", (center[0] - 9, center[1] + 9), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (235, 235, 235), 2, cv2.LINE_AA)

    @staticmethod
    def _draw_center_message(frame, title, subtitle):
        height, width = frame.shape[:2]
        box_left = max(12, width // 2 - 230)
        box_right = min(width - 12, width // 2 + 230)
        box_top = max(130, height // 2 - 65)
        box_bottom = box_top + 112
        cv2.rectangle(frame, (box_left, box_top), (box_right, box_bottom), (20, 28, 36), -1)
        cv2.rectangle(frame, (box_left, box_top), (box_right, box_bottom), (70, 220, 255), 3)
        cv2.putText(frame, title, (box_left + 25, box_top + 45), cv2.FONT_HERSHEY_SIMPLEX, 0.82, (70, 220, 255), 2, cv2.LINE_AA)
        cv2.putText(frame, subtitle, (box_left + 25, box_top + 82), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (245, 245, 245), 2, cv2.LINE_AA)
