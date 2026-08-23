import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from src.assets import load_game_assets
from src.game import FallingItem, GameState, GyulCatchGame, ItemType
from src.game_ui import draw_game
from src.save_data import PlayerProgress, SaveDataStore


class MemoryStore:
    def __init__(self):
        self.progress = PlayerProgress()
        self.saved = 0

    def load(self):
        return self.progress

    def save(self, progress):
        self.progress = progress
        self.saved += 1


def item(item_type):
    return FallingItem(100, 100, 90, 180, 25, item_type)


class GyulCatchGameTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()
        self.game = GyulCatchGame(self.store, random.Random(4))

    def test_countdown_starts_only_after_request(self):
        self.game.update(0.1, (480, 640, 3), {}, 1)
        self.assertEqual(self.game.state, GameState.READY)
        self.game.update(0.1, (480, 640, 3), {}, 1, start_requested=True)
        self.assertEqual(self.game.state, GameState.COUNTDOWN)

    @patch("src.game.play_event")
    def test_seven_catches_start_fever(self, _play_event):
        self.game.start_countdown(2)
        self.game.state = GameState.PLAYING
        for _ in range(7):
            self.game._collect_item(item(ItemType.NORMAL_GYUL))
        self.assertTrue(self.game.is_fever)
        self.assertEqual(self.game.fever_count, 1)
        self.assertEqual(self.game.combo, 7)

    def test_mint_suit_blocks_first_bomb(self):
        self.game.start_countdown(2)
        self.game.run_coins = 8
        self.game.combo = 4
        self.game._collect_item(item(ItemType.BOMB))
        self.assertEqual(self.game.run_coins, 8)
        self.assertEqual(self.game.combo, 4)
        self.assertFalse(self.game.mint_shield_available)

    @patch("src.game.play_event")
    def test_three_fevers_unlock_gold_and_save_coins(self, _play_event):
        self.game.start_countdown(1)
        self.game.run_coins = 42
        self.game.best_combo = 11
        self.game.fever_count = 3
        self.game._finish_run()
        self.assertEqual(self.game.state, GameState.RESULT)
        self.assertTrue(self.game.progress.gold_suit_unlocked)
        self.assertEqual(self.game.progress.total_coins, 42)
        self.assertEqual(self.game.progress.high_score, 42)
        self.assertEqual(self.store.saved, 1)

    def test_save_data_recovers_from_invalid_json(self):
        with tempfile.TemporaryDirectory() as temporary_dir:
            path = Path(temporary_dir) / "save_data.json"
            path.write_text("not json", encoding="utf-8")
            progress = SaveDataStore(path).load()
            self.assertEqual(progress, PlayerProgress())
            self.assertIn("total_coins", path.read_text(encoding="utf-8"))

    def test_ui_draws_ready_fever_and_result_states(self):
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        draw_game(frame, self.game, {}, 1)
        self.assertGreater(int(frame.sum()), 0)

        self.game.state = GameState.PLAYING
        self.game.fever_time_left = 4.0
        draw_game(frame, self.game, {"left_wrist": (300, 300)}, 2, load_game_assets())

        self.game.state = GameState.RESULT
        self.game.gold_unlocked_this_run = True
        draw_game(frame, self.game, {}, 3)
        self.assertGreater(int(frame.sum()), 1000)


if __name__ == "__main__":
    unittest.main()
