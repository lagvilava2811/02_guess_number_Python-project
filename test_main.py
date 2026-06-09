import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from main import Game, JsonFileStorage, ScoreManager


class FixedRandom:
    def randint(self, start, end):
        return start


class GuessNumberTests(unittest.TestCase):
    def test_storage_creates_empty_scores_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "data" / "scores.json"
            storage = JsonFileStorage(file_path)

            storage.ensure_storage()

            self.assertTrue(file_path.exists())
            self.assertEqual(storage.load(), [])

    def test_score_manager_adds_score(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "scores.json"
            score_manager = ScoreManager(JsonFileStorage(file_path))

            score_manager.add_score("Ana", "Easy", 3)

            scores = score_manager.scores
            self.assertEqual(len(scores), 1)
            self.assertEqual(scores[0]["player"], "Ana")
            self.assertEqual(scores[0]["difficulty"], "Easy")
            self.assertEqual(scores[0]["attempts"], 3)

    def test_generate_secret_uses_difficulty_range(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            score_manager = ScoreManager(JsonFileStorage(Path(temp_dir) / "scores.json"))
            game = Game(score_manager, FixedRandom())
            difficulty = {"name": "Easy", "start": 5, "end": 10, "max_attempts": 3}

            self.assertEqual(game._generate_secret(difficulty), 5)

    def test_game_loop_returns_attempts_when_guess_is_correct(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            score_manager = ScoreManager(JsonFileStorage(Path(temp_dir) / "scores.json"))
            game = Game(score_manager)
            difficulty = {"name": "Easy", "start": 1, "end": 10, "max_attempts": 3}

            with patch.object(game, "_read_int", return_value=7):
                attempts = game._game_loop(secret=7, difficulty=difficulty)

            self.assertEqual(attempts, 1)

    def test_show_scores_does_not_filter_when_no_scores_exist(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            score_manager = ScoreManager(JsonFileStorage(Path(temp_dir) / "scores.json"))
            game = Game(score_manager)

            with patch.object(game, "_read_choice", side_effect=AssertionError("Filter should not be asked")):
                with patch("sys.stdout", new=StringIO()) as output:
                    game.show_scores()

            self.assertIn("No scores yet.", output.getvalue())

    def test_show_scores_does_not_filter_single_difficulty_scores(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            score_manager = ScoreManager(JsonFileStorage(Path(temp_dir) / "scores.json"))
            score_manager.add_score("Ana", "Easy", 3)
            score_manager.add_score("Gio", "Easy", 4)
            game = Game(score_manager)

            with patch.object(game, "_read_choice", side_effect=AssertionError("Filter should not be asked")):
                with patch("sys.stdout", new=StringIO()) as output:
                    game.show_scores()

            self.assertIn("Ana | Easy | 3 attempts", output.getvalue())

    def test_run_exits_when_exit_option_is_selected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            score_manager = ScoreManager(JsonFileStorage(Path(temp_dir) / "scores.json"))
            game = Game(score_manager)

            with patch.object(game, "_read_choice", return_value="3"):
                with patch("sys.stdout", new=StringIO()) as output:
                    game.run()

            self.assertIn("Goodbye!", output.getvalue())


if __name__ == "__main__":
    unittest.main()
