import shutil
import subprocess
import time
from pathlib import Path

import cv2

from .assets import load_assets
from .config import ASSETS_DIR, CAMERA_INDEX, ROOT_DIR, WINDOW_NAME
from .game import GyulCatchGame
from .pose_tracker import PoseTracker
from .renderer import render_scene
from .state_machine import DemoState, DemoStateMachine


def ensure_assets():
    required = [
        "head_shell.png",
        "face_happy.png",
        "face_power.png",
        "torso.png",
        "left_arm.png",
        "right_arm.png",
        "left_leg.png",
        "right_leg.png",
        "cape.png",
        "action_star.png",
    ]
    if all((ASSETS_DIR / name).exists() for name in required):
        return

    script_path = ROOT_DIR / "generate_assets.ps1"
    if shutil.which("powershell"):
        subprocess.run(
            ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(script_path)],
            check=True,
        )
    elif shutil.which("pwsh"):
        subprocess.run(["pwsh", "-File", str(script_path)], check=True)
    else:
        missing = [name for name in required if not (ASSETS_DIR / name).exists()]
        raise RuntimeError(f"Missing assets and no PowerShell runtime found: {missing}")


def run():
    ensure_assets()
    assets = load_assets()
    tracker = PoseTracker()
    state_machine = DemoStateMachine()
    game = GyulCatchGame()

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        raise RuntimeError("Could not open webcam. Check your camera connection and permissions.")

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    last_time = time.time()

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            frame = cv2.flip(frame, 1)
            now = time.time()
            dt = max(0.001, now - last_time)
            last_time = now

            pose_frame = tracker.process(frame)
            key = cv2.waitKey(1) & 0xFF
            reset_requested = key in (ord("r"), ord("R"))
            start_game_requested = key in (ord("g"), ord("G"))
            pose_points = {}

            if pose_frame:
                pose_points = pose_frame.points
                state_machine.update(
                    pose_frame.transform_gesture,
                    pose_frame.selection_gesture,
                    reset_requested,
                    dt,
                )
                render_scene(frame, pose_frame, assets, state_machine)
            else:
                state_machine.update(False, None, reset_requested, dt)
                cv2.putText(frame, "Stand in view so pose landmarks can be tracked", (18, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.putText(frame, "Show your upper body clearly and step back a little", (18, 64), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 140, 255), 2, cv2.LINE_AA)
                cv2.putText(frame, "Good lighting helps MediaPipe find shoulders and hips", (18, 94), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (80, 200, 120), 2, cv2.LINE_AA)

            if state_machine.state == DemoState.GYULMAN:
                game.update(dt, frame.shape, pose_points, start_game_requested)
                game.draw(frame, pose_points)
            else:
                game.reset()

            cv2.imshow(WINDOW_NAME, frame)
            if key in (27, ord("q"), ord("Q")):
                break
    finally:
        cap.release()
        tracker.close()
        cv2.destroyAllWindows()
