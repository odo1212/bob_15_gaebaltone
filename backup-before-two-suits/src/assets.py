from dataclasses import dataclass
from pathlib import Path

import cv2

from .config import ASSETS_DIR


@dataclass
class AssetPack:
    head_shell: any
    face_happy: any
    face_power: any
    torso: any
    left_arm: any
    right_arm: any
    left_leg: any
    right_leg: any
    cape: any
    action_star: any


def _load_rgba(path: Path):
    image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise FileNotFoundError(f"Missing asset: {path}")
    if image.shape[2] == 3:
        image = cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)
    return image


def load_assets() -> AssetPack:
    return AssetPack(
        head_shell=_load_rgba(ASSETS_DIR / "head_shell.png"),
        face_happy=_load_rgba(ASSETS_DIR / "face_happy.png"),
        face_power=_load_rgba(ASSETS_DIR / "face_power.png"),
        torso=_load_rgba(ASSETS_DIR / "torso.png"),
        left_arm=_load_rgba(ASSETS_DIR / "left_arm.png"),
        right_arm=_load_rgba(ASSETS_DIR / "right_arm.png"),
        left_leg=_load_rgba(ASSETS_DIR / "left_leg.png"),
        right_leg=_load_rgba(ASSETS_DIR / "right_leg.png"),
        cape=_load_rgba(ASSETS_DIR / "cape.png"),
        action_star=_load_rgba(ASSETS_DIR / "action_star.png"),
    )
