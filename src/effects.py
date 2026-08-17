from math import cos, pi, sin

import cv2

from .config import WHITE, YELLOW


def draw_transform_effect(frame, center, progress: float):
    h, w = frame.shape[:2]
    radius = int(min(h, w) * (0.12 + progress * 0.28))
    ring_alpha = max(0.0, 1.0 - progress)
    overlay = frame.copy()
    cv2.circle(overlay, center, radius, YELLOW, 6)
    cv2.circle(overlay, center, max(20, radius // 2), WHITE, 3)

    for i in range(10):
        angle = (2 * pi * i / 10.0) + progress * pi * 2.2
        px = int(center[0] + cos(angle) * radius * 1.1)
        py = int(center[1] + sin(angle) * radius * 1.1)
        cv2.circle(overlay, (px, py), 6, YELLOW, -1)

    alpha = max(0.15, ring_alpha * 0.9)
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)

    if progress < 0.3:
        flash = frame.copy()
        cv2.rectangle(flash, (0, 0), (w, h), WHITE, -1)
        flash_alpha = (0.3 - progress) * 1.7
        cv2.addWeighted(flash, flash_alpha, frame, 1 - flash_alpha, 0, frame)
