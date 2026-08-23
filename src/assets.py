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


def _load_rgba(path: Path):
    image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise FileNotFoundError(f"Missing asset: {path}")
    if image.shape[2] == 3:
        image = cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)
    return image


def _color_variant(image, hue, saturation=190, brighten=False):
    variant = image.copy()
    hsv = cv2.cvtColor(variant[:, :, :3], cv2.COLOR_BGR2HSV)
    colored = (hsv[:, :, 1] > 55) & (hsv[:, :, 2] > 85) & (variant[:, :, 3] > 0)
    hsv[:, :, 0][colored] = hue
    hsv[:, :, 1][colored] = saturation
    if brighten:
        hsv[:, :, 2][colored] = np.minimum(hsv[:, :, 2][colored].astype(np.int16) + 35, 255).astype(np.uint8)
    variant[:, :, :3] = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    return variant


def _make_mint_pack(source: AssetPack) -> AssetPack:
    return AssetPack(**{
        field: _color_variant(getattr(source, field), 88)
        for field in source.__dataclass_fields__
    })


def _make_gold_pack(source: AssetPack) -> AssetPack:
    return AssetPack(**{
        field: _color_variant(getattr(source, field), 24, 220, brighten=True)
        for field in source.__dataclass_fields__
    })


def load_assets() -> dict[int, AssetPack]:
    orange = AssetPack(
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
    return {1: orange, 2: _make_mint_pack(orange), 3: _make_gold_pack(orange)}
