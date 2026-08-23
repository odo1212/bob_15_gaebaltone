import cv2

from .trash_game import TrashGameState

WHITE = (245, 245, 245)
TRAIL_COLOR = (60, 170, 255)
NORMAL_COLOR = (70, 100, 130)
SPECIAL_COLOR = (60, 60, 220)
GLOW = (40, 150, 255)
DARK = (20, 28, 36)
LIFE_COLOR = (60, 90, 245)


def draw_trash_game(frame, game, points):
    _draw_trail(frame, game.trail)
    for item in game.items:
        _draw_item(frame, item)
    if game.state == TrashGameState.PLAYING:
        _draw_hand_glow(frame, points.get("left_wrist"))
    _draw_hud(frame, game)
    if game.hit_flash > 0.0:
        _flash_overlay(frame, (40, 40, 220), min(0.35, game.hit_flash))
    if game.state == TrashGameState.GAME_OVER:
        _draw_game_over(frame, game)


def _draw_trail(frame, trail):
    for i in range(1, len(trail)):
        a, b = trail[i - 1], trail[i]
        alpha = max(0.0, 1.0 - b.age)
        if alpha <= 0.03:
            continue
        color = tuple(int(channel * alpha) for channel in TRAIL_COLOR)
        thickness = max(2, int(11 * alpha))
        cv2.line(frame, (int(a.x), int(a.y)), (int(b.x), int(b.y)), color, thickness, cv2.LINE_AA)


def _draw_item(frame, item):
    center = (int(item.x), int(item.y))
    color = SPECIAL_COLOR if item.is_special else NORMAL_COLOR
    cv2.circle(frame, center, item.radius, color, -1, cv2.LINE_AA)
    cv2.circle(frame, center, item.radius, (25, 25, 35), 3, cv2.LINE_AA)
    if item.is_special:
        cv2.circle(frame, center, item.radius + 6, (90, 90, 255), 2, cv2.LINE_AA)

    bar_w = item.radius * 2
    bar_x = center[0] - item.radius
    bar_y = center[1] - item.radius - 14
    ratio = max(0.0, item.hp / item.max_hp)
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + 6), (60, 60, 60), -1)
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + int(bar_w * ratio), bar_y + 6), (60, 220, 100), -1)


def _draw_hand_glow(frame, hand):
    if hand is None:
        return
    cv2.circle(frame, hand, 26, GLOW, -1, cv2.LINE_AA)
    cv2.circle(frame, hand, 26, WHITE, 2, cv2.LINE_AA)


def _draw_hud(frame, game):
    cv2.rectangle(frame, (10, 10), (230, 78), DARK, -1)
    cv2.rectangle(frame, (10, 10), (230, 78), GLOW, 2)
    cv2.putText(frame, f"SCORE {game.score}", (24, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.6, WHITE, 2, cv2.LINE_AA)
    lives_text = "LIVES " + "* " * game.lives
    cv2.putText(frame, lives_text, (24, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.55, LIFE_COLOR, 2, cv2.LINE_AA)


def _flash_overlay(frame, color, alpha):
    overlay = frame.copy()
    overlay[:] = color
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)


def _draw_game_over(frame, game):
    height, width = frame.shape[:2]
    left, right = width // 2 - 220, width // 2 + 220
    top, bottom = height // 2 - 110, height // 2 + 110
    overlay = frame.copy()
    cv2.rectangle(overlay, (left, top), (right, bottom), DARK, -1)
    cv2.addWeighted(overlay, 0.88, frame, 0.12, 0, frame)
    cv2.rectangle(frame, (left, top), (right, bottom), GLOW, 3)
    cv2.putText(frame, "GAME OVER", (left + 40, top + 60), cv2.FONT_HERSHEY_SIMPLEX, 0.95, WHITE, 3, cv2.LINE_AA)
    cv2.putText(frame, f"SCORE {game.score}", (left + 40, top + 110), cv2.FONT_HERSHEY_SIMPLEX, 0.75, GLOW, 2, cv2.LINE_AA)
    cv2.putText(frame, "Press R to choose again", (left + 40, top + 150), cv2.FONT_HERSHEY_SIMPLEX, 0.5, WHITE, 1, cv2.LINE_AA)
