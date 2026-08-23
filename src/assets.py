from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .config import ASSETS_DIR


@dataclass
class AssetPack:
    head_shell: Any
    face_happy: Any
    face_power: Any
    torso: Any
    left_arm: Any
    right_arm: Any
    left_leg: Any
    right_leg: Any
    cape: Any
    action_star: Any


@dataclass
class GameAssetPack:
    normal: Any
    golden: Any
    time: Any
    bomb: Any


def _load_rgba(path: Path):
    image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise FileNotFoundError(f"Missing asset: {path}")
    if image.shape[2] == 3:
        image = cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)
    return image


def _load_suit_pack(suffix: str, blank_face, blank_part, action_star) -> AssetPack:
    return AssetPack(
        head_shell=_load_rgba(ASSETS_DIR / f"head_shell{suffix}.png"),
        face_happy=blank_face.copy(),
        face_power=blank_face.copy(),
        torso=_load_rgba(ASSETS_DIR / f"torso{suffix}.png"),
        left_arm=_load_rgba(ASSETS_DIR / f"left_arm{suffix}.png"),
        right_arm=_load_rgba(ASSETS_DIR / f"right_arm{suffix}.png"),
        left_leg=_load_rgba(ASSETS_DIR / f"left_leg{suffix}.png"),
        right_leg=_load_rgba(ASSETS_DIR / f"right_leg{suffix}.png"),
        cape=blank_part.copy(),
        action_star=action_star.copy(),
    )


def _load_hidden_pack(blank_face) -> AssetPack:
    blank_part = np.zeros((16, 16, 4), dtype=np.uint8)
    return AssetPack(
        head_shell=_load_rgba(ASSETS_DIR / "hidden_headband.png"),
        face_happy=blank_face.copy(),
        face_power=blank_face.copy(),
        torso=_load_rgba(ASSETS_DIR / "hidden_torso.png"),
        left_arm=blank_part.copy(),
        right_arm=blank_part.copy(),
        left_leg=_load_rgba(ASSETS_DIR / "hidden_left_leg.png"),
        right_leg=_load_rgba(ASSETS_DIR / "hidden_right_leg.png"),
        cape=blank_part.copy(),
        action_star=_load_rgba(ASSETS_DIR / "hidden_staff.png"),
    )


def load_assets() -> dict[int, AssetPack]:
    face_template = _load_rgba(ASSETS_DIR / "face_happy.png")
    blank_face = np.zeros_like(face_template)
    blank_part = np.zeros((16, 16, 4), dtype=np.uint8)
    action_star = _load_rgba(ASSETS_DIR / "action_star.png")
    orange = _load_suit_pack("", blank_face, blank_part, action_star)
    mint_stone = _load_suit_pack("_stone", blank_face, blank_part, action_star)
    hidden = _load_hidden_pack(blank_face)
    return {1: orange, 2: mint_stone, 3: hidden}


def load_game_assets() -> GameAssetPack:
    return GameAssetPack(
        normal=_load_rgba(ASSETS_DIR / "item_normal.png"),
        golden=_load_rgba(ASSETS_DIR / "item_golden.png"),
        time=_load_rgba(ASSETS_DIR / "item_time.png"),
        bomb=_load_rgba(ASSETS_DIR / "item_bomb.png"),
    )
