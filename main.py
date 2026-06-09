import json
import random
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
SCORES_FILE = DATA_DIR / "scores.json"
MAX_SCORES_TO_DISPLAY = 10
JSON_INDENT = 2


OPTION_PLAY = "1"
OPTION_SCORES = "2"
OPTION_EXIT = "3"


class JsonFileStorage:

    def __init__(self, file_path):
        self._file_path = Path(file_path)

    def ensure_storage(self):
        try:
            self._file_path.parent.mkdir(exist_ok=True)
            if not self._file_path.exists():
                self._file_path.write_text("[]", encoding="utf-8")
        except Exception as e:
            print(f"Failed to ensure storage structure: {e}")

    def load(self):

        try:
            content = self._file_path.read_text(encoding="utf-8")
            return json.loads(content)
        except FileNotFoundError:
            print("Scores file not found. Starting with empty scores.")
            return []
        except json.JSONDecodeError as e:
            print(f"Error decoding scores from JSON. File might be corrupted: {e}")
            return []
        except Exception as e:
            print(f"An unexpected error occurred while reading scores: {e}")
            return []

    def save(self, data):
        try:
            self._file_path.write_text(json.dumps(data, ensure_ascii=False, indent=JSON_INDENT), encoding="utf-8")
        except Exception as e:
            print(f"Failed to save scores due to an error: {e}")


class ScoreManager:

    def __init__(self, storage):
        self._storage = storage
        self._cache = []
        self._cache_loaded = False
        self._storage.ensure_storage()

    def _ensure_cache_loaded(self):
        if not self._cache_loaded:
            try:
                self._cache = self._storage.load()
            except Exception as e:
                print(f"Error loading scores: {e}")
                self._cache = []
            self._cache_loaded = True

    @property
    def scores(self):
      self._ensure_cache_loaded()
      return [dict(score) for score in self._cache]
    def add_score(self, player, difficulty, attempts):
      
        self._ensure_cache_loaded()

        new_score = {
            "player": player,
            "difficulty": difficulty,
            "attempts": attempts,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        self._cache.append(new_score)
        self._storage.save(self._cache)


class Game:
 
    DIFFICULTIES = {
        "1": {"name": "Easy", "start": 1, "end": 20, "max_attempts": 8},
        "2": {"name": "Medium", "start": 1, "end": 50, "max_attempts": 10},
        "3": {"name": "Hard", "start": 1, "end": 100, "max_attempts": 12},
    }
    MAX_PLAYER_NAME_LENGTH = 20

    def __init__(self, score_manager, random_generator=None):
       
        self._score_manager = score_manager
        self._random = random_generator or random.Random()
        self._menu_actions = {
            OPTION_PLAY: self.play_until_finished,
            OPTION_SCORES: self.show_scores,
        }

    def _read_int(self, prompt, minimum=None, maximum=None):
        while True:
            try:
                number = int(input(prompt).strip())
            except ValueError:
                print("Error: enter an integer.")
                continue

            if minimum is not None and number < minimum:
                print(f"The number must be at least {minimum}.")
                continue
            if maximum is not None and number > maximum:
                print(f"The number must be at most {maximum}.")
                continue
            return number

    def _read_choice(self, prompt, choices):
       
        allowed_choices = "/".join(choices)
        while True:
            choice = input(prompt).strip()
            if choice in choices:
                return choice
            print(f"Error: choose {allowed_choices}.")

    def _get_player_name(self):
       
        while True:
            player = input("Enter your name: ").strip()
            if not player:
                return "Player"
            if len(player) <= self.MAX_PLAYER_NAME_LENGTH:
                return player
            print(f"Error: name must be at most {self.MAX_PLAYER_NAME_LENGTH} characters.")

    def _choose_difficulty(self):
       
        print("\nChoose difficulty:")
        for key, data in self.DIFFICULTIES.items():
            print(f"{key}. {data['name']} ({data['start']}-{data['end']}, {data['max_attempts']} attempts)")

        choice = self._read_choice("Difficulty: ", self.DIFFICULTIES.keys())
        return self.DIFFICULTIES[choice]

    def _generate_secret(self, difficulty):
        
        return self._random.randint(difficulty["start"], difficulty["end"])

    def _game_loop(self, secret, difficulty):
       
        attempts = 0
        print(f"\nGuess a number from {difficulty['start']} to {difficulty['end']}.")
        
        while attempts < difficulty["max_attempts"]:
            guess = self._read_int("Your guess: ", difficulty["start"], difficulty["end"])
            attempts += 1

            if guess == secret:
                print(f"Correct! Attempts: {attempts}")
                return attempts
            
            if guess < secret:
                print("Hint: the number is higher.")
            else:
                print("Hint: the number is lower.")
                
        print(f"No attempts left. The correct number was: {secret}")
        return None

    def play(self):
      
        player = self._get_player_name()
        difficulty = self._choose_difficulty()
        secret = self._generate_secret(difficulty)
        
        attempts = self._game_loop(secret, difficulty)
        
        if attempts is not None:
            self._score_manager.add_score(player, difficulty["name"], attempts)

    def _ask_play_again(self):
      
        choice = self._read_choice("Play again? (y/n): ", {"y", "n"})
        return choice == "y"

    def play_until_finished(self):
       
        while True:
            self.play()
            if not self._ask_play_again():
                break

    def _get_score_difficulties(self, scores):
        
        return {score.get("difficulty") for score in scores if score.get("difficulty")}

    def _filter_scores_by_difficulty(self, scores):
      
        if len(self._get_score_difficulties(scores)) <= 1:
            return scores

        choice = self._read_choice("Filter by difficulty? (y/n): ", {"y", "n"})
        if choice != "y":
            return scores

        difficulty = self._choose_difficulty()
        return [score for score in scores if score.get("difficulty") == difficulty["name"]]

    def _print_scores(self, scores):
       
        top_scores = scores[:MAX_SCORES_TO_DISPLAY]
        for index, score in enumerate(top_scores, start=1):
            print(f"{index}. {score['player']} | {score['difficulty']} | {score['attempts']} attempts | {score['date']}")

    def show_scores(self):
       
        scores = self._score_manager.scores
        print("\n--- Best Scores ---")

        if not scores:
            print("No scores yet.")
            return

        scores = self._filter_scores_by_difficulty(scores)
        best_scores = sorted(scores, key=lambda item: item["attempts"])
        
        if not best_scores:
            print("No scores found for this difficulty.")
            return

        self._print_scores(best_scores)

    def run(self):
     
        while True:
            print("\n=== Guess Number ===")
            print(f"{OPTION_PLAY}. Play")
            print(f"{OPTION_SCORES}. Best scores")
            print(f"{OPTION_EXIT}. Exit")

            choice = self._read_choice("Choose: ", {OPTION_PLAY, OPTION_SCORES, OPTION_EXIT})
            if choice == OPTION_EXIT:
                print("Goodbye!")
                break
            self._menu_actions[choice]()


def main():
   
    storage = JsonFileStorage(SCORES_FILE)
    score_manager = ScoreManager(storage)
    game = Game(score_manager)
    game.run()


if __name__ == "__main__":
    main()
