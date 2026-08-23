import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

import cv2

from .assets import load_assets, load_game_assets
from .config import ASSETS_DIR, CAMERA_INDEX, RESULTS_DIR, ROOT_DIR, WINDOW_NAME
from .game import GameState, GyulCatchGame
from .game_select import GameSelector, draw_game_select
from .game_ui import draw_game
from .pose_tracker import PoseTracker
from .renderer import render_scene
from .state_machine import DemoState, DemoStateMachine
from .trash_game import TrashSlashGame
from .trash_ui import draw_trash_game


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
        "head_shell_stone.png",
        "torso_stone.png",
        "left_arm_stone.png",
        "right_arm_stone.png",
        "left_leg_stone.png",
        "right_leg_stone.png",
        "hidden_headband.png",
        "hidden_torso.png",
        "hidden_left_leg.png",
        "hidden_right_leg.png",
        "hidden_staff.png",
        "item_normal.png",
        "item_golden.png",
        "item_time.png",
        "item_bomb.png",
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
    game_assets = load_game_assets()
    tracker = PoseTracker()
    state_machine = DemoStateMachine()
    game = GyulCatchGame()
    selector = GameSelector()
    trash_game = TrashSlashGame()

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
            reset_requested = key in (ord("r"), ord("R")) or game.reset_transform_requested
            start_game_requested = key in (ord("g"), ord("G"))
            save_result_requested = key in (ord("s"), ord("S"))
            pose_points = {}

            if state_machine.state == DemoState.IDLE:
                if key == ord("1"):
                    state_machine.select_suit(1)
                elif key == ord("2"):
                    state_machine.select_suit(2)
                elif key == ord("3") and game.progress.gold_suit_unlocked:
                    state_machine.select_suit(3)

            if pose_frame:
                pose_points = pose_frame.points
                selection_gesture = pose_frame.selection_gesture
                if (
                    pose_frame.cross_gesture
                    and state_machine.state == DemoState.IDLE
                    and game.progress.gold_suit_unlocked
                ):
                    selection_gesture = 3
                state_machine.update(
                    pose_frame.transform_gesture,
                    selection_gesture,
                    reset_requested,
                    dt,
                )
                render_scene(
                    frame,
                    pose_frame,
                    assets,
                    state_machine,
                    game.progress.gold_suit_unlocked,
                )
            else:
                state_machine.update(False, None, reset_requested, dt)
                cv2.putText(frame, "Stand in view so pose landmarks can be tracked", (18, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.putText(frame, "Show your upper body clearly and step back a little", (18, 64), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 140, 255), 2, cv2.LINE_AA)
                cv2.putText(frame, "Good lighting helps MediaPipe find shoulders and hips", (18, 94), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (80, 200, 120), 2, cv2.LINE_AA)

            if state_machine.state == DemoState.GYULMAN:
                if selector.selected is None:
                    selector.update(dt, pose_points, frame.shape)
                    draw_game_select(frame, selector, pose_points)
                elif selector.selected == "gyul":
                    game.update(
                        dt,
                        frame.shape,
                        pose_points,
                        state_machine.selected_suit,
                        start_requested=start_game_requested,
                        start_gesture=bool(pose_frame and pose_frame.start_gesture),
                        retry_gesture=bool(pose_frame and pose_frame.transform_gesture),
                        reset_gesture=bool(pose_frame and pose_frame.cross_gesture),
                        tracking=pose_frame is not None,
                    )
                    draw_game(frame, game, pose_points, state_machine.selected_suit, game_assets)
                    if save_result_requested and game.state == GameState.RESULT:
                        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
                        result_path = RESULTS_DIR / f"gyulman-result-{datetime.now():%Y%m%d-%H%M%S}.png"
                        cv2.imwrite(str(result_path), frame)
                        game.combo_message = "RESULT SAVED!"
                        game.combo_message_elapsed = 1.2
                else:
                    trash_game.update(dt, frame.shape, pose_points)
                    draw_trash_game(frame, trash_game, pose_points)
            else:
                game.reset()
                selector.reset()
                trash_game.reset()

            cv2.imshow(WINDOW_NAME, frame)
            if key in (27, ord("q"), ord("Q")):
                break
    finally:
        cap.release()
        tracker.close()
        cv2.destroyAllWindows()
