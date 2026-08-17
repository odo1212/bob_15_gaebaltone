from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets" / "generated"

WINDOW_NAME = "Gyulman AR Demo"
CAMERA_INDEX = 0
TRANSFORM_SECONDS = 1.5
GESTURE_HOLD_SECONDS = 0.45
SUIT_SELECT_HOLD_SECONDS = 0.30
VISIBILITY_THRESHOLD = 0.2

ORANGE = (40, 140, 255)
WHITE = (245, 245, 245)
GREEN = (80, 200, 120)
YELLOW = (70, 220, 255)
RED = (40, 60, 220)
