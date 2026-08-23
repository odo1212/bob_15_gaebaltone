from dataclasses import dataclass
from enum import Enum, auto
from math import hypot
import random

from .config import (
    TRASH_DAMAGE_PER_HIT,
    TRASH_HIT_COOLDOWN_SECONDS,
    TRASH_ITEM_TIMEOUT_SECONDS,
    TRASH_LIVES,
    TRASH_NORMAL_HP,
    TRASH_SPECIAL_CHANCE,
    TRASH_SPECIAL_HP,
    TRASH_TRAIL_LIFETIME_SECONDS,
)


class TrashGameState(Enum):
    PLAYING = auto()
    GAME_OVER = auto()


@dataclass
class TrashItem:
    x: float
    y: float
    radius: int
    hp: int
    max_hp: int
    is_special: bool
    age: float = 0.0
    hit_cooldown: float = 0.0


@dataclass
class TrailPoint:
    x: float
    y: float
    age: float = 0.0


SPAWN_INTERVAL_RANGE = (0.9, 1.5)


def _point_segment_distance(px, py, ax, ay, bx, by):
    abx, aby = bx - ax, by - ay
    length_sq = abx * abx + aby * aby
    if length_sq <= 1e-6:
        return hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / length_sq))
    closest_x = ax + abx * t
    closest_y = ay + aby * t
    return hypot(px - closest_x, py - closest_y)


class TrashSlashGame:
    def __init__(self, random_source=None):
        self.random = random_source or random.Random()
        self.reset()

    def reset(self):
        self.state = TrashGameState.PLAYING
        self.lives = TRASH_LIVES
        self.score = 0
        self.items: list[TrashItem] = []
        self.trail: list[TrailPoint] = []
        self.spawn_elapsed = 0.0
        self.next_spawn_interval = self.random.uniform(*SPAWN_INTERVAL_RANGE)
        self.hit_flash = 0.0

    def update(self, dt, frame_shape, points):
        if self.state != TrashGameState.PLAYING:
            return
        dt = min(max(dt, 0.001), 0.1)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self._update_trail(dt, points.get("left_wrist"))

        height, width = frame_shape[:2]
        self.spawn_elapsed += dt
        if self.spawn_elapsed >= self.next_spawn_interval:
            self.spawn_elapsed = 0.0
            self.next_spawn_interval = self.random.uniform(*SPAWN_INTERVAL_RANGE)
            self._spawn_item(width, height)

        remaining = []
        for item in self.items:
            item.age += dt
            item.hit_cooldown = max(0.0, item.hit_cooldown - dt)
            if item.hit_cooldown <= 0.0 and self._trail_hits(item):
                item.hp -= TRASH_DAMAGE_PER_HIT
                item.hit_cooldown = TRASH_HIT_COOLDOWN_SECONDS
            if item.hp <= 0:
                self.score += item.max_hp
                continue
            if item.age >= TRASH_ITEM_TIMEOUT_SECONDS:
                self._take_hit()
                continue
            remaining.append(item)
        self.items = remaining

        if self.lives <= 0:
            self.state = TrashGameState.GAME_OVER
            self.items.clear()
            self.trail.clear()

    def _update_trail(self, dt, hand):
        for point in self.trail:
            point.age += dt
        self.trail = [point for point in self.trail if point.age < TRASH_TRAIL_LIFETIME_SECONDS]
        if hand is not None:
            self.trail.append(TrailPoint(float(hand[0]), float(hand[1]), 0.0))

    def _spawn_item(self, width, height):
        margin = 60
        x = self.random.randint(margin, max(margin, width - margin))
        y = self.random.randint(int(height * 0.18), int(height * 0.68))
        is_special = self.random.random() < TRASH_SPECIAL_CHANCE
        hp = TRASH_SPECIAL_HP if is_special else TRASH_NORMAL_HP
        radius = 34 if is_special else 28
        self.items.append(TrashItem(x=x, y=y, radius=radius, hp=hp, max_hp=hp, is_special=is_special))

    def _trail_hits(self, item):
        hit_radius = item.radius + 16
        if len(self.trail) == 1:
            point = self.trail[0]
            return hypot(item.x - point.x, item.y - point.y) <= hit_radius
        for i in range(1, len(self.trail)):
            a, b = self.trail[i - 1], self.trail[i]
            if _point_segment_distance(item.x, item.y, a.x, a.y, b.x, b.y) <= hit_radius:
                return True
        return False

    def _take_hit(self):
        self.lives = max(0, self.lives - 1)
        self.hit_flash = 0.35
