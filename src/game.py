from dataclasses import dataclass
from enum import Enum, auto
from math import hypot, sin
import random

from .config import (
    BOMB_PENALTY, COUNTDOWN_SECONDS, DEMO_MODE, FEVER_COMBO_REQUIRED,
    FEVER_DURATION, FEVER_UNLOCK_REQUIRED, GAME_DURATION,
    GESTURE_ACTION_HOLD_SECONDS, GOLDEN_GYUL_COINS, GOLDEN_UNLOCK_COINS,
    GOLD_FEVER_COMBO_REQUIRED, NORMAL_GYUL_COINS, POSE_PAUSE_SECONDS,
    TIME_GYUL_BONUS, TIME_GYUL_UNLOCK_COINS,
)
from .save_data import SaveDataStore
from .sound import play_event


class GameState(Enum):
    READY = auto()
    COUNTDOWN = auto()
    PLAYING = auto()
    RESULT = auto()


class ItemType(Enum):
    NORMAL_GYUL = auto()
    GOLDEN_GYUL = auto()
    TIME_GYUL = auto()
    BOMB = auto()


@dataclass
class FallingItem:
    x: float
    y: float
    previous_y: float
    speed: float
    radius: int
    item_type: ItemType
    animation_phase: float = 0.0


@dataclass
class FloatingText:
    text: str
    x: float
    y: float
    color: tuple[int, int, int]
    lifetime: float = 0.8


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    color: tuple[int, int, int]
    lifetime: float
    radius: int


class GyulCatchGame:
    def __init__(self, store=None, random_source=None):
        self.random = random_source or random.Random()
        self.store = store or SaveDataStore()
        self.progress = self.store.load()
        self.reset()

    @property
    def is_fever(self):
        return self.fever_time_left > 0.0

    @property
    def fever_combo_required(self):
        return GOLD_FEVER_COMBO_REQUIRED if self.selected_suit == 3 else FEVER_COMBO_REQUIRED

    @property
    def rank(self):
        if self.run_coins >= 50:
            return "S"
        if self.run_coins >= 35:
            return "A"
        if self.run_coins >= 20:
            return "B"
        return "C"

    def reset(self):
        self.state = GameState.READY
        self.selected_suit = 1
        self._reset_run(1)

    def start_countdown(self, selected_suit):
        if selected_suit == 3 and not self.progress.gold_suit_unlocked:
            selected_suit = 1
        self._reset_run(selected_suit)
        self.state = GameState.COUNTDOWN

    def _reset_run(self, selected_suit):
        self.selected_suit = selected_suit
        self.run_coins = 0
        self.combo = 0
        self.best_combo = 0
        self.fever_count = 0
        self.fever_time_left = 0.0
        self.time_left = GAME_DURATION
        self.countdown_left = COUNTDOWN_SECONDS
        self.spawn_elapsed = 0.0
        self.elapsed_play = 0.0
        self.items: list[FallingItem] = []
        self.floating_texts: list[FloatingText] = []
        self.particles: list[Particle] = []
        self.normal_gyul_count = 0
        self.golden_gyul_count = 0
        self.time_gyul_count = 0
        self.bomb_hit_count = 0
        self.mint_shield_available = True
        self.tracking_lost_elapsed = 0.0
        self.is_paused = False
        self.action_hold = 0.0
        self.reset_hold = 0.0
        self.reset_transform_requested = False
        self.gold_unlocked_this_run = False
        self.screen_flash = 0.0
        self.screen_shake = 0.0
        self.golden_announcement = 0.0
        self.combo_message = ""
        self.combo_message_elapsed = 0.0
        self.result_saved = False

    def update(
        self, dt, frame_shape, points, selected_suit, start_requested=False,
        start_gesture=False, retry_gesture=False, reset_gesture=False,
        tracking=True,
    ):
        dt = min(max(dt, 0.001), 0.1)
        self._update_effects(dt)

        if self.state == GameState.READY:
            self._update_action_hold(dt, start_requested, start_gesture)
            if start_requested or self.action_hold >= GESTURE_ACTION_HOLD_SECONDS:
                self.start_countdown(selected_suit)
            return

        if self.state == GameState.RESULT:
            self._update_action_hold(dt, start_requested, retry_gesture)
            self.reset_hold = self.reset_hold + dt if reset_gesture else 0.0
            if start_requested or self.action_hold >= GESTURE_ACTION_HOLD_SECONDS:
                self.start_countdown(selected_suit)
            elif self.reset_hold >= GESTURE_ACTION_HOLD_SECONDS:
                self.reset_transform_requested = True
            return

        if self.state == GameState.COUNTDOWN:
            self.countdown_left = max(0.0, self.countdown_left - dt)
            if self.countdown_left <= 0.0:
                self.state = GameState.PLAYING
            return

        self.tracking_lost_elapsed = 0.0 if tracking else self.tracking_lost_elapsed + dt
        self.is_paused = self.tracking_lost_elapsed >= POSE_PAUSE_SECONDS
        if self.is_paused:
            return
        self._update_playing(dt, frame_shape, points)

    def _update_action_hold(self, dt, key_requested, pose_gesture):
        if key_requested:
            self.action_hold = GESTURE_ACTION_HOLD_SECONDS
        else:
            self.action_hold = self.action_hold + dt if pose_gesture else 0.0

    def _update_playing(self, dt, frame_shape, points):
        height, width = frame_shape[:2]
        self.time_left = max(0.0, self.time_left - dt)
        self.elapsed_play += dt
        self.spawn_elapsed += dt

        if self.is_fever:
            self.fever_time_left = max(0.0, self.fever_time_left - dt)
            if self.fever_time_left <= 0.0:
                self.combo = 0

        spawn_interval, speed_range, bomb_chance = self._difficulty()
        while self.spawn_elapsed >= spawn_interval:
            self.spawn_elapsed -= spawn_interval
            self._spawn_item(width, speed_range, bomb_chance)

        hands = [point for name in ("left_wrist", "right_wrist") if (point := points.get(name)) is not None]
        remaining = []
        for item in self.items:
            item.previous_y = item.y
            item.y += item.speed * dt
            item.animation_phase += dt * 5.0
            if self._caught(item, hands):
                self._collect_item(item)
            elif item.y - item.radius > height:
                if item.item_type != ItemType.BOMB and not self.is_fever:
                    self._break_combo("MISSED")
            else:
                remaining.append(item)
        self.items = remaining

        if self.time_left <= 0.0:
            self._finish_run()

    def _difficulty(self):
        if self.is_fever:
            return 0.28, (180.0, 240.0), 0.0
        if self.time_left <= 5.0:
            return 0.35, (210.0, 270.0), 0.25
        if self.elapsed_play < 5.0:
            return 0.70, (145.0, 180.0), 0.0
        if self.elapsed_play < 15.0:
            return 0.55, (165.0, 210.0), 0.15
        return 0.45, (190.0, 240.0), 0.20

    def _spawn_item(self, width, speed_range, bomb_chance):
        roll = self.random.random()
        golden_chance = 0.0
        if self.run_coins >= GOLDEN_UNLOCK_COINS:
            golden_chance = 0.25 if self.is_fever else (0.18 if self.run_coins >= 30 else 0.12)
        time_chance = 0.04 if self.run_coins >= TIME_GYUL_UNLOCK_COINS and not self.is_fever else 0.0
        if roll < time_chance:
            item_type = ItemType.TIME_GYUL
        elif roll < time_chance + golden_chance:
            item_type = ItemType.GOLDEN_GYUL
            self.golden_announcement = 0.8
        elif roll < time_chance + golden_chance + bomb_chance:
            item_type = ItemType.BOMB
        else:
            item_type = ItemType.NORMAL_GYUL

        radius = self.random.randint(22, 30)
        if item_type == ItemType.GOLDEN_GYUL:
            radius = int(radius * 1.2)
        margin = radius + 12
        x = self.random.randint(margin, max(margin, width - margin))
        self.items.append(FallingItem(
            x=x, y=-radius, previous_y=-radius,
            speed=self.random.uniform(*speed_range), radius=radius,
            item_type=item_type, animation_phase=self.random.uniform(0.0, 6.28),
        ))

    @staticmethod
    def _caught(item, hands):
        collision_radius = item.radius + 34
        for hand_x, hand_y in hands:
            closest_y = min(max(hand_y, item.previous_y), item.y)
            if hypot(item.x - hand_x, closest_y - hand_y) <= collision_radius:
                return True
        return False

    def _collect_item(self, item):
        if item.item_type == ItemType.BOMB:
            self._hit_bomb(item)
            return
        value = self._coin_value(item.item_type)
        self.run_coins += value
        self.combo += 1
        self.best_combo = max(self.best_combo, self.combo)
        if item.item_type == ItemType.NORMAL_GYUL:
            self.normal_gyul_count += 1
        elif item.item_type == ItemType.GOLDEN_GYUL:
            self.golden_gyul_count += 1
        elif item.item_type == ItemType.TIME_GYUL:
            self.time_gyul_count += 1
            self.time_left += TIME_GYUL_BONUS

        color = {ItemType.NORMAL_GYUL: (60, 180, 255), ItemType.GOLDEN_GYUL: (40, 235, 255), ItemType.TIME_GYUL: (255, 210, 70)}[item.item_type]
        suffix = f"+{value}" + ("  +3 SEC" if item.item_type == ItemType.TIME_GYUL else "")
        self._add_feedback(item.x, item.y, suffix, color, 12 if item.item_type == ItemType.GOLDEN_GYUL else 7)
        self._update_combo_message()
        if not self.is_fever and self.combo >= self.fever_combo_required:
            self._start_fever()

    def _coin_value(self, item_type):
        if item_type == ItemType.GOLDEN_GYUL:
            value = 7 if self.selected_suit == 3 else GOLDEN_GYUL_COINS
        else:
            value = 2 if self.selected_suit == 3 and item_type == ItemType.NORMAL_GYUL else NORMAL_GYUL_COINS
        if self.selected_suit == 1 and item_type == ItemType.NORMAL_GYUL and self.random.random() < 0.20:
            value = 2
        return value * (2 if self.is_fever else 1)

    def _hit_bomb(self, item):
        if self.selected_suit == 2 and self.mint_shield_available:
            self.mint_shield_available = False
            self._add_feedback(item.x, item.y, "SHIELD!", (120, 255, 160), 12)
            return
        penalty = 4 if self.selected_suit == 3 else (3 if self.selected_suit == 1 else BOMB_PENALTY)
        self.run_coins = max(0, self.run_coins - penalty)
        self.bomb_hit_count += 1
        self._break_combo(f"BOMB  -{penalty}")
        self._add_feedback(item.x, item.y, f"-{penalty}", (50, 70, 245), 14)
        self.screen_flash = 0.35
        self.screen_shake = 0.30
        play_event("bomb")

    def _break_combo(self, message):
        if self.combo > 0:
            self.combo = 0
            self.combo_message = message
            self.combo_message_elapsed = 0.45

    def _update_combo_message(self):
        messages = {3: "NICE!", 5: "GREAT!"}
        if self.combo in messages:
            self.combo_message = messages[self.combo]
        elif self.combo >= 10:
            self.combo_message = f"{self.combo} COMBO!"
        else:
            return
        self.combo_message_elapsed = 0.8

    def _start_fever(self):
        self.fever_time_left = FEVER_DURATION
        self.fever_count += 1
        self.combo_message = "FEVER TIME!"
        self.combo_message_elapsed = 1.2
        self.screen_flash = 0.5
        play_event("fever")

    def _finish_run(self):
        self.state = GameState.RESULT
        self.items.clear()
        if self.result_saved:
            return
        unlock_required = 1 if DEMO_MODE else FEVER_UNLOCK_REQUIRED
        if self.fever_count >= unlock_required and not self.progress.gold_suit_unlocked:
            self.progress.gold_suit_unlocked = True
            self.gold_unlocked_this_run = True
            play_event("unlock")
        self.progress.total_coins += self.run_coins
        self.progress.high_score = max(self.progress.high_score, self.run_coins)
        self.progress.best_combo = max(self.progress.best_combo, self.best_combo)
        self.store.save(self.progress)
        self.result_saved = True

    def _add_feedback(self, x, y, text, color, particle_count):
        self.floating_texts.append(FloatingText(text, x, y, color))
        for _ in range(particle_count):
            self.particles.append(Particle(
                x=x, y=y, vx=self.random.uniform(-95.0, 95.0),
                vy=self.random.uniform(-130.0, -35.0), color=color,
                lifetime=self.random.uniform(0.35, 0.75), radius=self.random.randint(2, 6),
            ))

    def _update_effects(self, dt):
        self.screen_flash = max(0.0, self.screen_flash - dt)
        self.screen_shake = max(0.0, self.screen_shake - dt)
        self.golden_announcement = max(0.0, self.golden_announcement - dt)
        self.combo_message_elapsed = max(0.0, self.combo_message_elapsed - dt)
        for text in self.floating_texts:
            text.y -= 45.0 * dt
            text.lifetime -= dt
        self.floating_texts = [text for text in self.floating_texts if text.lifetime > 0.0]
        for particle in self.particles:
            particle.x += particle.vx * dt
            particle.y += particle.vy * dt
            particle.vy += 180.0 * dt
            particle.lifetime -= dt
        self.particles = [particle for particle in self.particles if particle.lifetime > 0.0]

    @staticmethod
    def item_draw_x(item):
        return item.x + sin(item.animation_phase) * 9.0 if item.item_type == ItemType.GOLDEN_GYUL else item.x
