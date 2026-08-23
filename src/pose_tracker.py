from dataclasses import dataclass
from typing import Dict, Optional

import cv2
import mediapipe as mp

from .config import (
    POWER_POSE_WRIST_ABOVE_SHOULDER_PX,
    SELECTION_WRIST_ABOVE_SHOULDER_PX,
    TRANSFORM_WRIST_ABOVE_NOSE_PX,
    VISIBILITY_THRESHOLD,
)


try:
    POSE = mp.solutions.pose
except AttributeError:
    from mediapipe.python.solutions import pose as POSE


@dataclass
class PoseFrame:
    points: Dict[str, tuple]
    visibility: Dict[str, float]
    transform_gesture: bool
    selection_gesture: Optional[int]
    power_pose: bool
    start_gesture: bool
    cross_gesture: bool


LANDMARK_NAMES = {
    "nose": POSE.PoseLandmark.NOSE,
    "left_ear": POSE.PoseLandmark.LEFT_EAR,
    "right_ear": POSE.PoseLandmark.RIGHT_EAR,
    "left_shoulder": POSE.PoseLandmark.LEFT_SHOULDER,
    "right_shoulder": POSE.PoseLandmark.RIGHT_SHOULDER,
    "left_elbow": POSE.PoseLandmark.LEFT_ELBOW,
    "right_elbow": POSE.PoseLandmark.RIGHT_ELBOW,
    "left_wrist": POSE.PoseLandmark.LEFT_WRIST,
    "right_wrist": POSE.PoseLandmark.RIGHT_WRIST,
    "left_index": POSE.PoseLandmark.LEFT_INDEX,
    "right_index": POSE.PoseLandmark.RIGHT_INDEX,
    "left_hip": POSE.PoseLandmark.LEFT_HIP,
    "right_hip": POSE.PoseLandmark.RIGHT_HIP,
    "left_knee": POSE.PoseLandmark.LEFT_KNEE,
    "right_knee": POSE.PoseLandmark.RIGHT_KNEE,
    "left_ankle": POSE.PoseLandmark.LEFT_ANKLE,
    "right_ankle": POSE.PoseLandmark.RIGHT_ANKLE,
    "left_heel": POSE.PoseLandmark.LEFT_HEEL,
    "right_heel": POSE.PoseLandmark.RIGHT_HEEL,
    "left_foot_index": POSE.PoseLandmark.LEFT_FOOT_INDEX,
    "right_foot_index": POSE.PoseLandmark.RIGHT_FOOT_INDEX,
}


class PoseTracker:
    def __init__(self):
        self.pose = POSE.Pose(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._smoothed_points = {}
        self._missing_frames = {}

    def _stabilize_points(self, raw_points):
        points = {}
        hold_frames = 4
        stable_landmarks = {
            "nose",
            "left_ear",
            "right_ear",
            "left_shoulder",
            "right_shoulder",
            "left_hip",
            "right_hip",
        }
        for name in LANDMARK_NAMES:
            if name in raw_points:
                current = raw_points[name]
                previous = self._smoothed_points.get(name, current)
                smoothing = 0.68 if name in stable_landmarks else 0.84
                stable = (
                    int(previous[0] * (1.0 - smoothing) + current[0] * smoothing),
                    int(previous[1] * (1.0 - smoothing) + current[1] * smoothing),
                )
                self._smoothed_points[name] = stable
                self._missing_frames[name] = 0
                points[name] = stable
                continue

            missing = self._missing_frames.get(name, 0) + 1
            self._missing_frames[name] = missing
            if name in stable_landmarks and missing <= hold_frames and name in self._smoothed_points:
                points[name] = self._smoothed_points[name]
        return points

    def process(self, frame_bgr) -> Optional[PoseFrame]:
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        result = self.pose.process(frame_rgb)
        if not result.pose_landmarks:
            return None

        height, width = frame_bgr.shape[:2]
        raw_points = {}
        visibility = {}
        for name, idx in LANDMARK_NAMES.items():
            lm = result.pose_landmarks.landmark[idx]
            visibility[name] = float(lm.visibility)
            if lm.visibility >= VISIBILITY_THRESHOLD:
                raw_points[name] = (int(lm.x * width), int(lm.y * height))

        points = self._stabilize_points(raw_points)

        required_core = {"nose", "left_shoulder", "right_shoulder", "left_hip", "right_hip"}
        if not required_core.issubset(points.keys()):
            return None

        transform_gesture = False
        selection_gesture = None
        if "left_wrist" in points and "right_wrist" in points:
            nose_y = points["nose"][1]
            transform_gesture = (
                points["left_wrist"][1] < nose_y - TRANSFORM_WRIST_ABOVE_NOSE_PX
                and points["right_wrist"][1] < nose_y - TRANSFORM_WRIST_ABOVE_NOSE_PX
            )

        shoulder_y = min(points["left_shoulder"][1], points["right_shoulder"][1])
        raised_wrists = [
            point
            for name in ("left_wrist", "right_wrist")
            if (point := points.get(name)) is not None
            and point[1] < shoulder_y - SELECTION_WRIST_ABOVE_SHOULDER_PX
        ]
        if len(raised_wrists) == 1:
            shoulder_center_x = (points["left_shoulder"][0] + points["right_shoulder"][0]) / 2
            selection_gesture = 1 if raised_wrists[0][0] < shoulder_center_x else 2

        power_pose = False
        if "right_wrist" in points and "right_shoulder" in points:
            power_pose = (
                points["right_wrist"][1]
                < points["right_shoulder"][1] - POWER_POSE_WRIST_ABOVE_SHOULDER_PX
            )
        if not power_pose and "left_wrist" in points and "left_shoulder" in points:
            power_pose = (
                points["left_wrist"][1]
                < points["left_shoulder"][1] - POWER_POSE_WRIST_ABOVE_SHOULDER_PX
            )

        start_gesture = False
        cross_gesture = False
        if "left_wrist" in points and "right_wrist" in points:
            left_wrist = points["left_wrist"]
            right_wrist = points["right_wrist"]
            shoulder_center_y = (points["left_shoulder"][1] + points["right_shoulder"][1]) / 2
            hip_center_y = (points["left_hip"][1] + points["right_hip"][1]) / 2
            shoulder_width = abs(points["right_shoulder"][0] - points["left_shoulder"][0])
            wrist_span = abs(right_wrist[0] - left_wrist[0])
            wrists_at_shoulder_height = all(
                shoulder_center_y - 80 <= wrist[1] <= shoulder_center_y + 100
                for wrist in (left_wrist, right_wrist)
            )
            start_gesture = wrists_at_shoulder_height and wrist_span >= shoulder_width * 1.35

            wrist_distance = ((left_wrist[0] - right_wrist[0]) ** 2 + (left_wrist[1] - right_wrist[1]) ** 2) ** 0.5
            wrists_at_chest = all(
                shoulder_center_y - 20 <= wrist[1] <= hip_center_y
                for wrist in (left_wrist, right_wrist)
            )
            cross_gesture = wrists_at_chest and wrist_distance <= shoulder_width * 0.75

        return PoseFrame(
            points=points,
            visibility=visibility,
            transform_gesture=transform_gesture,
            selection_gesture=selection_gesture,
            power_pose=power_pose,
            start_gesture=start_gesture,
            cross_gesture=cross_gesture,
        )

    def close(self):
        self.pose.close()
