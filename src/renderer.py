from math import atan2, degrees, hypot

import cv2
import numpy as np

from .config import GREEN, ORANGE, RED, WHITE
from .effects import draw_transform_effect
from .state_machine import DemoState


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out_back(t):
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * pow(t - 1, 3) + c1 * pow(t - 1, 2)


def staged_progress(progress, start, duration=0.18):
    if progress <= start:
        return 0.0
    if progress >= start + duration:
        return 1.0
    local_t = (progress - start) / duration
    return ease_out_back(local_t)


TRANSFORM_STAGE_TIMINGS = {
    "cape": (0.00, 0.18),
    "torso": (0.12, 0.18),
    "head": (0.24, 0.18),
    "left_arm": (0.38, 0.18),
    "right_arm": (0.48, 0.18),
    "left_leg": (0.58, 0.18),
    "right_leg": (0.68, 0.18),
    "face": (0.80, 0.14),
}


SUIT_LAYOUTS = {
    1: {
        "head_width": 1.12,
        "head_ear_width": 1.85,
        "head_ear_y": 0.02,
        "torso_width": 1.36,
        "torso_height": 1.38,
        "torso_center": 0.52,
        "elbow_split": 0.50,
        "upper_arm_width": 0.70,
        "forearm_width": 0.42,
        "knee_split": 0.42,
        "upper_leg_width": 0.62,
        "lower_leg_width": 0.36,
    },
    2: {
        "head_width": 1.18,
        "head_ear_width": 1.90,
        "head_ear_y": -0.28,
        "torso_width": 1.44,
        "torso_height": 1.55,
        "torso_center": 0.55,
        "elbow_split": 0.49,
        "upper_arm_width": 0.66,
        "forearm_width": 0.40,
        "knee_split": 0.43,
        "upper_leg_width": 0.62,
        "lower_leg_width": 0.37,
    },
    3: {
        "head_width": 0.98,
        "head_ear_width": 1.92,
        "head_ear_y": -0.45,
        "torso_width": 1.44,
        "torso_height": 1.62,
        "torso_center": 0.58,
        "upper_arm_width": 0.0,
        "forearm_width": 0.0,
        "lower_leg_width": 0.36,
    },
}


def transform_stage_progress(transform_progress):
    return {
        name: staged_progress(transform_progress, start, duration)
        for name, (start, duration) in TRANSFORM_STAGE_TIMINGS.items()
    }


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
    frame[y1:y2, x1:x2] = (alpha * crop[:, :, :3] + (1 - alpha) * frame[y1:y2, x1:x2]).astype(np.uint8)


def transform_asset(asset, center, length, angle_deg, width_scale=0.36):
    src_h, src_w = asset.shape[:2]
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
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0, 0),
    )
    top_left = (int(center[0] - bound_w / 2), int(center[1] - bound_h / 2))
    return rotated, top_left


def draw_limb_fly_in(
    frame,
    asset,
    start,
    end,
    progress=1.0,
    width_scale=0.38,
    source_offset=(0, 0),
    length_scale=1.25,
    end_shift=0.0,
):
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    target_center = (
        (start[0] + end[0]) / 2 + dx * end_shift,
        (start[1] + end[1]) / 2 + dy * end_shift,
    )
    spawn_center = (target_center[0] + source_offset[0], target_center[1] + source_offset[1])
    center = (
        lerp(spawn_center[0], target_center[0], progress),
        lerp(spawn_center[1], target_center[1], progress),
    )
    length = hypot(dx, dy) * length_scale
    # OpenCV's positive rotation is counter-clockwise in image coordinates.
    angle = 90 - degrees(atan2(dy, dx))
    transformed, top_left = transform_asset(asset, center, length, angle, width_scale)
    blend_rgba(frame, transformed, top_left)


def draw_limb(frame, asset, start, end, width_scale=0.38):
    draw_limb_fly_in(frame, asset, start, end, 1.0, width_scale)


def split_two_parts(asset, split_ratio, overlap_ratio=0.055):
    height = asset.shape[0]
    overlap = max(2, int(height * overlap_ratio))
    split = int(height * split_ratio)
    return asset[:min(height, split + overlap)], asset[max(0, split - overlap):]


def extrapolate_endpoint(start, end, scale):
    return (
        int(end[0] + (end[0] - start[0]) * scale),
        int(end[1] + (end[1] - start[1]) * scale),
    )


def usable_extremity(root, joint, extremity, default_scale):
    segment_length = hypot(joint[0] - root[0], joint[1] - root[1])
    if extremity is not None:
        extremity_length = hypot(extremity[0] - joint[0], extremity[1] - joint[1])
        if segment_length * 0.12 <= extremity_length <= segment_length * 0.85:
            return extremity
    return extrapolate_endpoint(root, joint, default_scale)


def draw_articulated_arm(frame, asset, shoulder, elbow, wrist, hand_tip, progress, layout, source_offset):
    upper_arm, forearm_and_glove = split_two_parts(
        asset,
        layout["elbow_split"],
        overlap_ratio=0.075,
    )
    hand_tip = usable_extremity(elbow, wrist, hand_tip, 0.34)
    draw_limb_fly_in(
        frame,
        forearm_and_glove,
        elbow,
        hand_tip,
        progress,
        layout["forearm_width"],
        source_offset,
        length_scale=1.30,
    )
    draw_limb_fly_in(
        frame,
        upper_arm,
        shoulder,
        elbow,
        progress,
        layout["upper_arm_width"],
        source_offset,
        length_scale=1.28,
    )


def draw_articulated_leg(frame, asset, hip, knee, ankle, foot_tip, progress, layout, source_offset):
    upper_leg, lower_leg_and_boot = split_two_parts(
        asset,
        layout["knee_split"],
        overlap_ratio=0.07,
    )
    foot_tip = usable_extremity(knee, ankle, foot_tip, 0.30)
    draw_limb_fly_in(
        frame,
        lower_leg_and_boot,
        knee,
        foot_tip,
        progress,
        layout["lower_leg_width"],
        source_offset,
        length_scale=1.28,
    )
    draw_limb_fly_in(
        frame,
        upper_leg,
        hip,
        knee,
        progress,
        layout["upper_leg_width"],
        source_offset,
        length_scale=1.28,
    )


def draw_articulated_boot(frame, asset, knee, ankle, foot_tip, progress, layout, source_offset):
    foot_tip = usable_extremity(knee, ankle, foot_tip, 0.30)
    draw_limb_fly_in(
        frame,
        asset,
        knee,
        foot_tip,
        progress,
        layout["lower_leg_width"],
        source_offset,
        length_scale=1.12,
    )


def draw_centered_fly_in(frame, asset, target_center, width, height, progress=1.0, source_offset=(0, 0), angle=0):
    center = (
        lerp(target_center[0] + source_offset[0], target_center[0], progress),
        lerp(target_center[1] + source_offset[1], target_center[1], progress),
    )
    resized = cv2.resize(asset, (max(10, int(width)), max(10, int(height))), interpolation=cv2.INTER_AREA)
    if angle:
        matrix = cv2.getRotationMatrix2D((resized.shape[1] / 2, resized.shape[0] / 2), angle, 1.0)
        cos_v = abs(matrix[0, 0])
        sin_v = abs(matrix[0, 1])
        bound_w = int(resized.shape[0] * sin_v + resized.shape[1] * cos_v)
        bound_h = int(resized.shape[0] * cos_v + resized.shape[1] * sin_v)
        matrix[0, 2] += bound_w / 2 - resized.shape[1] / 2
        matrix[1, 2] += bound_h / 2 - resized.shape[0] / 2
        resized = cv2.warpAffine(
            resized,
            matrix,
            (bound_w, bound_h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0, 0),
        )
    blend_rgba(frame, resized, (int(center[0] - resized.shape[1] / 2), int(center[1] - resized.shape[0] / 2)))


def draw_centered(frame, asset, center, width, height, angle=0):
    draw_centered_fly_in(frame, asset, center, width, height, 1.0, (0, 0), angle)


def draw_status(frame, state, transform_hint, selection_hint, power_pose, selected_suit, gold_unlocked=False):
    state_color = {DemoState.IDLE: WHITE, DemoState.TRANSFORMING: ORANGE, DemoState.GYULMAN: GREEN}[state]
    cv2.putText(frame, f"STATE: {state.name}", (18, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.9, state_color, 2, cv2.LINE_AA)
    suit_name = {1: "ORANGE GYULMAN", 2: "MINT GYULMAN", 3: "HIDDEN SUIT"}.get(selected_suit, "ORANGE GYULMAN")
    cv2.putText(frame, f"SELECTED: {suit_name}", (18, 64), cv2.FONT_HERSHEY_SIMPLEX, 0.62, WHITE, 2, cv2.LINE_AA)
    if state == DemoState.IDLE:
        cv2.putText(
            frame,
            "One hand: screen-left ORANGE / screen-right MINT",
            (18, 94),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.54,
            WHITE,
            2,
            cv2.LINE_AA,
        )
        cv2.putText(frame, "Raise BOTH hands to transform", (18, 122), cv2.FONT_HERSHEY_SIMPLEX, 0.58, WHITE, 2, cv2.LINE_AA)
    else:
        cv2.putText(frame, "Press R to reset and choose again", (18, 94), cv2.FONT_HERSHEY_SIMPLEX, 0.58, WHITE, 2, cv2.LINE_AA)
    if transform_hint:
        cv2.putText(frame, "Transform gesture detected", (18, 152), cv2.FONT_HERSHEY_SIMPLEX, 0.6, ORANGE, 2, cv2.LINE_AA)
    elif selection_hint in (1, 2, 3) and state == DemoState.IDLE:
        hint_name = {1: "ORANGE", 2: "MINT", 3: "HIDDEN"}.get(selection_hint, "ORANGE")
        cv2.putText(frame, f"Selecting {hint_name}...", (18, 152), cv2.FONT_HERSHEY_SIMPLEX, 0.6, GREEN, 2, cv2.LINE_AA)
    if power_pose:
        cv2.putText(frame, "Power pose active", (18, 182), cv2.FONT_HERSHEY_SIMPLEX, 0.6, RED, 2, cv2.LINE_AA)

    height, width = frame.shape[:2]
    card_y = max(0, height - 56)
    card_w = min(170, max(95, (width - 56) // 3))
    cards = [
        (1, 14, "1  ORANGE", (40, 140, 255)),
        (2, width // 2 - card_w // 2, "2  MINT", (190, 205, 35)),
        (3, width - card_w - 14, "3  HIDDEN" if gold_unlocked else "3  LOCKED", (180, 100, 255) if gold_unlocked else (100, 100, 100)),
    ]
    for suit_id, x, label, color in cards:
        thickness = 4 if suit_id == selected_suit else 1
        cv2.rectangle(frame, (x, card_y), (x + card_w, height - 12), color, thickness)
        cv2.putText(frame, label, (x + 12, card_y + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.58, color, 2, cv2.LINE_AA)


def render_scene(frame, pose_frame, assets, state_machine, gold_unlocked=False):
    points = pose_frame.points
    assets = assets[state_machine.selected_suit]
    layout = SUIT_LAYOUTS[state_machine.selected_suit]
    left_shoulder = points["left_shoulder"]
    right_shoulder = points["right_shoulder"]
    left_hip = points["left_hip"]
    right_hip = points["right_hip"]
    shoulder_center = ((left_shoulder[0] + right_shoulder[0]) / 2, (left_shoulder[1] + right_shoulder[1]) / 2)
    hip_center = ((left_hip[0] + right_hip[0]) / 2, (left_hip[1] + right_hip[1]) / 2)
    body_dx = hip_center[0] - shoulder_center[0]
    body_dy = hip_center[1] - shoulder_center[1]
    body_len = hypot(body_dx, body_dy)
    body_angle = degrees(atan2(body_dy, body_dx)) - 90
    shoulder_width = hypot(right_shoulder[0] - left_shoulder[0], right_shoulder[1] - left_shoulder[1])

    transform_progress = 0.0
    if state_machine.state == DemoState.TRANSFORMING:
        transform_progress = min(1.0, state_machine.transform_elapsed / 1.5)
        draw_transform_effect(frame, (int(shoulder_center[0]), int(shoulder_center[1])), transform_progress)
    elif state_machine.state == DemoState.GYULMAN:
        transform_progress = 1.0

    if state_machine.state in (DemoState.TRANSFORMING, DemoState.GYULMAN):
        head_aspect = assets.head_shell.shape[0] / max(1, assets.head_shell.shape[1])
        left_ear = points.get("left_ear")
        right_ear = points.get("right_ear")
        if left_ear is not None and right_ear is not None:
            ear_width = hypot(right_ear[0] - left_ear[0], right_ear[1] - left_ear[1])
            ear_center = (
                (left_ear[0] + right_ear[0]) / 2,
                (left_ear[1] + right_ear[1]) / 2,
            )
            head_size = ear_width * layout["head_ear_width"]
            head_size = min(shoulder_width * 1.20, max(shoulder_width * 0.82, head_size))
            head_center = (
                ear_center[0],
                ear_center[1] + ear_width * layout["head_ear_y"],
            )
        else:
            head_size = shoulder_width * layout["head_width"]
            head_center = (points["nose"][0], points["nose"][1])
        head_height = head_size * min(1.4, max(0.35, head_aspect))
        torso_width = shoulder_width * layout["torso_width"]
        torso_height = body_len * layout["torso_height"]
        torso_center = (
            shoulder_center[0] + body_dx * layout["torso_center"],
            shoulder_center[1] + body_dy * layout["torso_center"],
        )

        stage_p = transform_stage_progress(transform_progress)
        cape_p = stage_p["cape"]
        torso_p = stage_p["torso"]
        head_p = stage_p["head"]
        left_arm_p = stage_p["left_arm"]
        right_arm_p = stage_p["right_arm"]
        left_leg_p = stage_p["left_leg"]
        right_leg_p = stage_p["right_leg"]
        face_p = stage_p["face"]

        if cape_p > 0:
            draw_centered_fly_in(
                frame,
                assets.cape,
                (shoulder_center[0], shoulder_center[1] + body_len * 0.4),
                shoulder_width * 2.4,
                body_len * 2.1,
                cape_p,
                (0, -body_len * 1.2),
            )
        for side, leg_asset, leg_p, source_sign in (
            ("left", assets.left_leg, left_leg_p, -1),
            ("right", assets.right_leg, right_leg_p, 1),
        ):
            hip = points[f"{side}_hip"]
            knee = points.get(f"{side}_knee")
            ankle = points.get(f"{side}_ankle")
            foot_tip = points.get(f"{side}_foot_index")
            if leg_p <= 0 or knee is None:
                continue
            source_offset = (source_sign * shoulder_width, body_len * 1.1)
            if state_machine.selected_suit == 3:
                if ankle is not None:
                    draw_articulated_boot(
                        frame,
                        leg_asset,
                        knee,
                        ankle,
                        foot_tip,
                        leg_p,
                        layout,
                        source_offset,
                    )
            elif ankle is not None:
                draw_articulated_leg(
                    frame,
                    leg_asset,
                    hip,
                    knee,
                    ankle,
                    foot_tip,
                    leg_p,
                    layout,
                    source_offset,
                )
            else:
                upper_leg, _ = split_two_parts(
                    leg_asset,
                    layout["knee_split"],
                    overlap_ratio=0.07,
                )
                draw_limb_fly_in(
                    frame,
                    upper_leg,
                    hip,
                    knee,
                    leg_p,
                    layout["upper_leg_width"],
                    source_offset,
                    length_scale=1.28,
                )

        if torso_p > 0:
            draw_centered_fly_in(
                frame,
                assets.torso,
                torso_center,
                torso_width,
                torso_height,
                torso_p,
                (0, body_len * 0.9),
                angle=body_angle,
            )

        for side, arm_asset, arm_p, source_sign in (
            ("left", assets.left_arm, left_arm_p, -1),
            ("right", assets.right_arm, right_arm_p, 1),
        ):
            wrist = points.get(f"{side}_wrist")
            elbow = points.get(f"{side}_elbow")
            hand_tip = points.get(f"{side}_index")
            if wrist is None or arm_p <= 0 or layout["upper_arm_width"] <= 0:
                continue
            source_offset = (source_sign * shoulder_width * 1.7, -body_len * 0.2)
            if elbow is not None:
                draw_articulated_arm(
                    frame,
                    arm_asset,
                    points[f"{side}_shoulder"],
                    elbow,
                    wrist,
                    hand_tip,
                    arm_p,
                    layout,
                    source_offset,
                )
            else:
                draw_limb_fly_in(
                    frame,
                    arm_asset,
                    points[f"{side}_shoulder"],
                    wrist,
                    arm_p,
                    0.32,
                    source_offset,
                )

        if head_p > 0:
            draw_centered_fly_in(
                frame,
                assets.head_shell,
                head_center,
                head_size,
                head_height,
                head_p,
                (0, -body_len * 1.1),
            )

        if face_p > 0:
            face_asset = assets.face_power if pose_frame.power_pose else assets.face_happy
            draw_centered_fly_in(
                frame,
                face_asset,
                (head_center[0], head_center[1] + head_size * 0.05),
                head_size * 0.62,
                head_size * 0.46,
                face_p,
                (0, -body_len * 0.5),
            )

        if state_machine.selected_suit == 3 and "right_wrist" in points and transform_progress >= 0.95:
            staff_height = max(170, body_len * 2.2)
            staff_width = staff_height * assets.action_star.shape[1] / max(1, assets.action_star.shape[0])
            staff_center = (
                points["right_wrist"][0],
                points["right_wrist"][1] - staff_height * 0.18,
            )
            draw_centered(frame, assets.action_star, staff_center, staff_width, staff_height)
        elif pose_frame.power_pose and "right_wrist" in points and transform_progress >= 0.95:
            action_pos = (points["right_wrist"][0] + 60, points["right_wrist"][1] - 80)
            draw_centered(frame, assets.action_star, action_pos, 90, 90, angle=20)

    if state_machine.state != DemoState.GYULMAN:
        draw_status(
            frame,
            state_machine.state,
            pose_frame.transform_gesture,
            pose_frame.selection_gesture,
            pose_frame.power_pose,
            state_machine.selected_suit,
            gold_unlocked,
        )
