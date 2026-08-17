from math import atan2, degrees, hypot

import cv2
import numpy as np

from .config import GREEN, ORANGE, RED, WHITE
from .effects import draw_transform_effect
from .state_machine import DemoState


def draw_debug_pose(frame, points):
    links = [
        ("left_shoulder", "right_shoulder"),
        ("left_shoulder", "left_wrist"),
        ("right_shoulder", "right_wrist"),
        ("left_shoulder", "left_hip"),
        ("right_shoulder", "right_hip"),
        ("left_hip", "right_hip"),
        ("left_hip", "left_ankle"),
        ("right_hip", "right_ankle"),
    ]
    for start_name, end_name in links:
        if start_name in points and end_name in points:
            cv2.line(frame, points[start_name], points[end_name], (70, 220, 255), 2, cv2.LINE_AA)

    for _, point in points.items():
        cv2.circle(frame, point, 5, (80, 200, 120), -1)


def blend_rgba(frame, asset, top_left):
    x, y = top_left
    h, w = asset.shape[:2]
    fh, fw = frame.shape[:2]
    if x >= fw or y >= fh or x + w <= 0 or y + h <= 0:
        return

    x1 = max(0, x)
    y1 = max(0, y)
    x2 = min(fw, x + w)
    y2 = min(fh, y + h)

    asset_x1 = x1 - x
    asset_y1 = y1 - y
    asset_x2 = asset_x1 + (x2 - x1)
    asset_y2 = asset_y1 + (y2 - y1)

    crop = asset[asset_y1:asset_y2, asset_x1:asset_x2]
    alpha = crop[:, :, 3:4] / 255.0
    frame[y1:y2, x1:x2] = (
        alpha * crop[:, :, :3] + (1 - alpha) * frame[y1:y2, x1:x2]
    ).astype(np.uint8)


def transform_asset(asset, center, length, angle_deg, width_scale=0.36):
    target_h = max(20, int(length))
    target_w = max(20, int(length * width_scale))
    resized = cv2.resize(asset, (target_w, target_h), interpolation=cv2.INTER_AREA)

    matrix = cv2.getRotationMatrix2D((target_w / 2, target_h / 2), angle_deg, 1.0)
    cos_v = abs(matrix[0, 0])
    sin_v = abs(matrix[0, 1])
    bound_w = int((target_h * sin_v) + (target_w * cos_v))
    bound_h = int((target_h * cos_v) + (target_w * sin_v))
    matrix[0, 2] += bound_w / 2 - target_w / 2
    matrix[1, 2] += bound_h / 2 - target_h / 2

    rotated = cv2.warpAffine(
        resized,
        matrix,
        (bound_w, bound_h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_TRANSPARENT,
    )
    top_left = (int(center[0] - bound_w / 2), int(center[1] - bound_h / 2))
    return rotated, top_left


def draw_limb(frame, asset, start, end, width_scale=0.38):
    center = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    length = hypot(end[0] - start[0], end[1] - start[1]) * 1.25
    angle = degrees(atan2(end[1] - start[1], end[0] - start[0])) - 90
    transformed, top_left = transform_asset(asset, center, length, angle, width_scale)
    blend_rgba(frame, transformed, top_left)


def draw_centered(frame, asset, center, width, height, angle=0):
    resized = cv2.resize(
        asset,
        (max(10, int(width)), max(10, int(height))),
        interpolation=cv2.INTER_AREA,
    )
    if angle:
        matrix = cv2.getRotationMatrix2D(
            (resized.shape[1] / 2, resized.shape[0] / 2),
            angle,
            1.0,
        )
        resized = cv2.warpAffine(
            resized,
            matrix,
            (resized.shape[1], resized.shape[0]),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_TRANSPARENT,
        )

    blend_rgba(
        frame,
        resized,
        (int(center[0] - resized.shape[1] / 2), int(center[1] - resized.shape[0] / 2)),
    )


def draw_status(frame, state, transform_hint, power_pose):
    state_color = {
        DemoState.IDLE: WHITE,
        DemoState.TRANSFORMING: ORANGE,
        DemoState.GYULMAN: GREEN,
    }[state]

    cv2.putText(
        frame,
        f"STATE: {state.name}",
        (18, 34),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.9,
        state_color,
        2,
        cv2.LINE_AA,
    )

    guide = "Raise both hands to transform" if state == DemoState.IDLE else "Press R to reset"
    cv2.putText(
        frame,
        guide,
        (18, 64),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        WHITE,
        2,
        cv2.LINE_AA,
    )

    if transform_hint:
        cv2.putText(
            frame,
            "Transform gesture detected",
            (18, 94),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            ORANGE,
            2,
            cv2.LINE_AA,
        )

    if power_pose:
        cv2.putText(
            frame,
            "Power pose active",
            (18, 124),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            RED,
            2,
            cv2.LINE_AA,
        )


def render_scene(frame, pose_frame, assets, state_machine):
    points = pose_frame.points
    draw_debug_pose(frame, points)

    left_shoulder = points["left_shoulder"]
    right_shoulder = points["right_shoulder"]
    left_hip = points["left_hip"]
    right_hip = points["right_hip"]

    shoulder_center = (
        (left_shoulder[0] + right_shoulder[0]) / 2,
        (left_shoulder[1] + right_shoulder[1]) / 2,
    )
    hip_center = (
        (left_hip[0] + right_hip[0]) / 2,
        (left_hip[1] + right_hip[1]) / 2,
    )

    body_len = hypot(
        hip_center[0] - shoulder_center[0],
        hip_center[1] - shoulder_center[1],
    )
    shoulder_width = hypot(
        right_shoulder[0] - left_shoulder[0],
        right_shoulder[1] - left_shoulder[1],
    )

    if state_machine.state == DemoState.TRANSFORMING:
        progress = min(1.0, state_machine.transform_elapsed / 1.5)
        draw_transform_effect(
            frame,
            (int(shoulder_center[0]), int(shoulder_center[1])),
            progress,
        )

    if state_machine.state in (DemoState.TRANSFORMING, DemoState.GYULMAN):
        draw_centered(
            frame,
            assets.cape,
            (shoulder_center[0], shoulder_center[1] + body_len * 0.4),
            shoulder_width * 2.4,
            body_len * 2.1,
        )
        draw_centered(
            frame,
            assets.torso,
            (shoulder_center[0], shoulder_center[1] + body_len * 0.55),
            shoulder_width * 1.8,
            body_len * 1.8,
        )

        if "left_wrist" in points:
            draw_limb(frame, assets.left_arm, points["left_shoulder"], points["left_wrist"], 0.33)
        if "right_wrist" in points:
            draw_limb(frame, assets.right_arm, points["right_shoulder"], points["right_wrist"], 0.33)
        if "left_ankle" in points:
            draw_limb(frame, assets.left_leg, points["left_hip"], points["left_ankle"], 0.38)
        if "right_ankle" in points:
            draw_limb(frame, assets.right_leg, points["right_hip"], points["right_ankle"], 0.38)

        head_center = (
            (left_shoulder[0] + right_shoulder[0]) / 2,
            points["nose"][1] - shoulder_width * 0.55,
        )
        head_size = shoulder_width * 1.5
        draw_centered(frame, assets.head_shell, head_center, head_size, head_size)

        face_asset = assets.face_power if pose_frame.power_pose else assets.face_happy
        draw_centered(
            frame,
            face_asset,
            (head_center[0], head_center[1] + head_size * 0.05),
            head_size * 0.62,
            head_size * 0.46,
        )

        if pose_frame.power_pose and "right_wrist" in points:
            action_pos = (points["right_wrist"][0] + 60, points["right_wrist"][1] - 80)
            draw_centered(frame, assets.action_star, action_pos, 90, 90, angle=20)

    draw_status(frame, state_machine.state, pose_frame.transform_gesture, pose_frame.power_pose)