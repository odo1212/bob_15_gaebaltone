from dataclasses import asdict, dataclass
import json
from pathlib import Path

from .config import SAVE_DATA_PATH


@dataclass
class PlayerProgress:
    total_coins: int = 0
    high_score: int = 0
    best_combo: int = 0
    gold_suit_unlocked: bool = False


class SaveDataStore:
    def __init__(self, path: Path = SAVE_DATA_PATH):
        self.path = path

    def load(self) -> PlayerProgress:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            return PlayerProgress(
                total_coins=max(0, int(raw.get("total_coins", 0))),
                high_score=max(0, int(raw.get("high_score", 0))),
                best_combo=max(0, int(raw.get("best_combo", 0))),
                gold_suit_unlocked=bool(raw.get("gold_suit_unlocked", False)),
            )
        except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
            progress = PlayerProgress()
            self.save(progress)
            return progress

    def save(self, progress: PlayerProgress):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.path.with_suffix(".tmp")
        temporary_path.write_text(
            json.dumps(asdict(progress), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary_path.replace(self.path)
