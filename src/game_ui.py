from math import cos, pi, sin

import cv2
import numpy as np

from .game import GameState, ItemType


WHITE = (245, 245, 245)
ORANGE = (45, 155, 255)
GOLD = (40, 225, 255)
HIDDEN_PINK = (180, 100, 255)
MINT = (170, 225, 65)
RED = (45, 65, 235)
DARK = (20, 28, 36)
_SPRITE_CACHE = {}


def draw_game(frame, game, points, selected_suit, item_assets=None):
    if game.is_fever:
        _draw_fever_background(frame, game, selected_suit)

    for item in game.items:
        _draw_item(frame, game, item, item_assets)
    _draw_particles(frame, game)
    _draw_hud(frame, game, selected_suit)
    _draw_floating_texts(frame, game)

    if game.state == GameState.READY:
        _draw_center_panel(frame, "GYUL FEVER CATCH", "Press G or spread both arms to start")
    elif game.state == GameState.COUNTDOWN:
        number = max(1, int(game.countdown_left) + 1)
        _draw_countdown(frame, str(number))
    elif game.state == GameState.RESULT:
        _draw_result(frame, game, selected_suit)
    elif game.is_paused:
        _draw_center_panel(frame, "GAME PAUSED", "Move back into the camera")
    elif game.time_left <= 5.0:
        _draw_countdown(frame, str(max(1, int(game.time_left) + 1)), compact=True)

    if game.golden_announcement > 0.0 and game.state == GameState.PLAYING:
        _center_text(frame, "GOLDEN GYUL!", 152, 0.9, GOLD, 3)
    if game.combo_message_elapsed > 0.0:
        is_penalty = game.combo_message in ("MISSED", "BOMB!")
        text_scale = 0.62 if is_penalty else 0.9
        _center_text(frame, game.combo_message, 176, text_scale, GOLD if game.is_fever else ORANGE, 2)
    if game.screen_flash > 0.0:
        color = (20, 190, 255) if game.is_fever else (30, 40, 220)
        _alpha_overlay(frame, color, min(0.24, game.screen_flash * 0.45))


def _draw_hud(frame, game, selected_suit):
    height, width = frame.shape[:2]
    panel_width = min(250, max(210, int(width * 0.31)))
    panel_x = max(10, width - panel_width - 10)
    cv2.rectangle(frame, (panel_x, 10), (width - 10, 110), DARK, -1)
    border = _suit_color(selected_suit)
    cv2.rectangle(frame, (panel_x, 10), (width - 10, 110), border, 2)
    _draw_coin_icon(frame, (panel_x + 23, 34), 12, GOLD)
    cv2.putText(frame, f"{game.run_coins} COINS", (panel_x + 43, 42), cv2.FONT_HERSHEY_SIMPLEX, 0.62, GOLD, 2, cv2.LINE_AA)
    cv2.putText(frame, f"TIME {game.time_left:04.1f}", (panel_x + 13, 72), cv2.FONT_HERSHEY_SIMPLEX, 0.55, WHITE, 2, cv2.LINE_AA)
    cv2.putText(frame, f"FEVER x{game.fever_count}", (panel_x + 132, 72), cv2.FONT_HERSHEY_SIMPLEX, 0.43, border, 1, cv2.LINE_AA)
    combo_color = GOLD if game.combo >= game.fever_combo_required - 1 else WHITE
    cv2.putText(frame, f"COMBO {game.combo}/{game.fever_combo_required}", (panel_x + 13, 99), cv2.FONT_HERSHEY_SIMPLEX, 0.48, combo_color, 2, cv2.LINE_AA)
    if selected_suit == 2:
        shield = "SHIELD READY" if game.mint_shield_available else "SHIELD USED"
        cv2.putText(frame, shield, (18, height - 78), cv2.FONT_HERSHEY_SIMPLEX, 0.55, MINT, 2, cv2.LINE_AA)
    if game.is_fever:
        _center_text(frame, f"FEVER {game.fever_time_left:03.1f}   COINS x2", 44, 0.72, GOLD, 2)


def _draw_item(frame, game, item, item_assets=None):
    center = (int(game.item_draw_x(item)), int(item.y))
    if item_assets is not None:
        if item.item_type == ItemType.GOLDEN_GYUL:
            cv2.circle(frame, center, item.radius + 9, (80, 245, 255), 3, cv2.LINE_AA)
        sprite = {
            ItemType.NORMAL_GYUL: item_assets.normal,
            ItemType.GOLDEN_GYUL: item_assets.golden,
            ItemType.TIME_GYUL: item_assets.time,
            ItemType.BOMB: item_assets.bomb,
        }[item.item_type]
        _draw_sprite(frame, sprite, center, item.radius * 2)
        return
    if item.item_type == ItemType.BOMB:
        _draw_bomb(frame, center, item.radius)
    elif item.item_type == ItemType.GOLDEN_GYUL:
        _draw_gyul(frame, center, item.radius, GOLD, (20, 155, 220), glow=True)
    elif item.item_type == ItemType.TIME_GYUL:
        _draw_time_gyul(frame, center, item.radius)
    else:
        _draw_gyul(frame, center, item.radius, ORANGE, (25, 90, 190))


def _draw_sprite(frame, sprite, center, target_size):
    key = (id(sprite), int(target_size))
    resized = _SPRITE_CACHE.get(key)
    if resized is None:
        height, width = sprite.shape[:2]
        scale = target_size / max(height, width)
        resized = cv2.resize(
            sprite,
            (max(1, int(width * scale)), max(1, int(height * scale))),
            interpolation=cv2.INTER_NEAREST,
        )
        _SPRITE_CACHE[key] = resized
    _blend_rgba(
        frame,
        resized,
        (int(center[0] - resized.shape[1] / 2), int(center[1] - resized.shape[0] / 2)),
    )


def _blend_rgba(frame, sprite, top_left):
    x, y = top_left
    height, width = sprite.shape[:2]
    frame_height, frame_width = frame.shape[:2]
    x1, y1 = max(0, x), max(0, y)
    x2, y2 = min(frame_width, x + width), min(frame_height, y + height)
    if x1 >= x2 or y1 >= y2:
        return
    crop = sprite[y1 - y:y2 - y, x1 - x:x2 - x]
    alpha = crop[:, :, 3:4].astype(np.float32) / 255.0
    frame[y1:y2, x1:x2] = (
        alpha * crop[:, :, :3] + (1.0 - alpha) * frame[y1:y2, x1:x2]
    ).astype(np.uint8)


def _draw_gyul(frame, center, radius, fill, outline, glow=False):
    if glow:
        cv2.circle(frame, center, radius + 9, (80, 245, 255), 3, cv2.LINE_AA)
        for angle in range(0, 360, 90):
            rad = angle * pi / 180.0
            start = (int(center[0] + cos(rad) * (radius + 12)), int(center[1] + sin(rad) * (radius + 12)))
            end = (int(center[0] + cos(rad) * (radius + 19)), int(center[1] + sin(rad) * (radius + 19)))
            cv2.line(frame, start, end, GOLD, 2, cv2.LINE_AA)
    cv2.circle(frame, center, radius, fill, -1, cv2.LINE_AA)
    cv2.circle(frame, center, radius, outline, 3, cv2.LINE_AA)
    cv2.ellipse(frame, (center[0] + 7, center[1] - radius + 2), (10, 5), -25, 0, 360, (55, 175, 75), -1, cv2.LINE_AA)


def _draw_time_gyul(frame, center, radius):
    _draw_gyul(frame, center, radius, (245, 190, 70), (195, 110, 35))
    cv2.circle(frame, center, max(8, radius // 2), WHITE, 2, cv2.LINE_AA)
    cv2.line(frame, center, (center[0], center[1] - radius // 3), WHITE, 2, cv2.LINE_AA)
    cv2.line(frame, center, (center[0] + radius // 4, center[1]), WHITE, 2, cv2.LINE_AA)


def _draw_bomb(frame, center, radius):
    cv2.circle(frame, center, radius, (35, 35, 45), -1, cv2.LINE_AA)
    cv2.circle(frame, center, radius, RED, 3, cv2.LINE_AA)
    cv2.line(frame, (center[0] + radius // 2, center[1] - radius // 2), (center[0] + radius, center[1] - radius), (70, 160, 255), 4, cv2.LINE_AA)
    cv2.putText(frame, "X", (center[0] - 9, center[1] + 9), cv2.FONT_HERSHEY_SIMPLEX, 0.7, WHITE, 2, cv2.LINE_AA)


def _draw_particles(frame, game):
    for particle in game.particles:
        cv2.circle(frame, (int(particle.x), int(particle.y)), particle.radius, particle.color, -1, cv2.LINE_AA)


def _draw_floating_texts(frame, game):
    for text in game.floating_texts:
        cv2.putText(frame, text.text, (int(text.x - 20), int(text.y)), cv2.FONT_HERSHEY_SIMPLEX, 0.65, text.color, 2, cv2.LINE_AA)


def _draw_fever_background(frame, game, selected_suit):
    height, width = frame.shape[:2]
    color = _suit_color(selected_suit)
    pulse = 3 + int((game.fever_time_left * 5) % 5)
    cv2.rectangle(frame, (pulse, pulse), (width - pulse - 1, height - pulse - 1), color, 5)
    for index in range(12):
        x = int((index * 97 + game.fever_time_left * 110) % max(1, width))
        y = int((index * 53) % max(1, height))
        cv2.line(frame, (x, y), (x - 28, y + 55), color, 2, cv2.LINE_AA)


def _draw_countdown(frame, text, compact=False):
    height, width = frame.shape[:2]
    scale = 1.7 if compact else 3.5
    thickness = 4 if compact else 8
    size, _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
    y = 225 if compact else height // 2 + size[1] // 2
    cv2.putText(frame, text, (width // 2 - size[0] // 2, y), cv2.FONT_HERSHEY_SIMPLEX, scale, GOLD, thickness, cv2.LINE_AA)


def _draw_result(frame, game, selected_suit):
    height, width = frame.shape[:2]
    left = max(12, width // 2 - 270)
    right = min(width - 12, width // 2 + 270)
    top = max(115, height // 2 - 190)
    bottom = min(height - 66, top + 370)
    overlay = frame.copy()
    cv2.rectangle(overlay, (left, top), (right, bottom), DARK, -1)
    cv2.addWeighted(overlay, 0.90, frame, 0.10, 0, frame)
    border = GOLD if game.gold_unlocked_this_run else _suit_color(selected_suit)
    cv2.rectangle(frame, (left, top), (right, bottom), border, 3)
    _center_text(frame, "RESULT", top + 42, 1.0, border, 3)
    cv2.putText(frame, f"RANK {game.rank}", (left + 32, top + 92), cv2.FONT_HERSHEY_SIMPLEX, 1.05, GOLD, 3, cv2.LINE_AA)
    rows = [
        ("RUN COINS", game.run_coins),
        ("TOTAL COINS", game.progress.total_coins),
        ("BEST COMBO", game.best_combo),
        ("FEVER", game.fever_count),
        ("GOLDEN GYUL", game.golden_gyul_count),
        ("BOMB HITS", game.bomb_hit_count),
    ]
    for index, (label, value) in enumerate(rows):
        y = top + 128 + index * 31
        cv2.putText(frame, label, (left + 32, y), cv2.FONT_HERSHEY_SIMPLEX, 0.54, WHITE, 1, cv2.LINE_AA)
        cv2.putText(frame, str(value), (right - 95, y), cv2.FONT_HERSHEY_SIMPLEX, 0.62, border, 2, cv2.LINE_AA)
    if game.gold_unlocked_this_run:
        _center_text(frame, "SECRET HIDDEN SUIT UNLOCKED!", bottom - 54, 0.62, HIDDEN_PINK, 2)
    else:
        _center_text(frame, "3 FEVERS IN ONE RUN = SECRET SUIT", bottom - 54, 0.48, WHITE, 1)
    _center_text(frame, "G: RETRY   S: SAVE   X ARMS: SUIT SELECT", bottom - 22, 0.43, WHITE, 1)


def _draw_center_panel(frame, title, subtitle):
    height, width = frame.shape[:2]
    left = max(12, width // 2 - 245)
    right = min(width - 12, width // 2 + 245)
    top = max(135, height // 2 - 70)
    bottom = top + 125
    cv2.rectangle(frame, (left, top), (right, bottom), DARK, -1)
    cv2.rectangle(frame, (left, top), (right, bottom), ORANGE, 3)
    _center_text(frame, title, top + 48, 0.90, ORANGE, 2)
    _center_text(frame, subtitle, top + 88, 0.51, WHITE, 1)


def _draw_coin_icon(frame, center, radius, color):
    cv2.circle(frame, center, radius, color, -1, cv2.LINE_AA)
    cv2.circle(frame, center, radius, (25, 145, 190), 2, cv2.LINE_AA)
    cv2.line(frame, (center[0], center[1] - radius + 3), (center[0] + 6, center[1] - radius - 3), (60, 170, 70), 3, cv2.LINE_AA)


def _center_text(frame, text, y, scale, color, thickness):
    width = frame.shape[1]
    size, _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
    cv2.putText(frame, text, (max(4, width // 2 - size[0] // 2), int(y)), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def _alpha_overlay(frame, color, alpha):
    overlay = np.full_like(frame, color, dtype=np.uint8)
    cv2.addWeighted(overlay, alpha, frame, 1.0 - alpha, 0, frame)


def _suit_color(selected_suit):
    return {1: ORANGE, 2: MINT, 3: HIDDEN_PINK}.get(selected_suit, ORANGE)
