"""Settings and persistent data for the UNO game."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
ASSET_DIR = BASE_DIR / "assets"
SAVE_DIR = BASE_DIR / "save"
SETTINGS_FILE = SAVE_DIR / "settings.json"
STATS_FILE = SAVE_DIR / "statistics.json"

DEFAULT_WIDTH = 1280
DEFAULT_HEIGHT = 720
FPS = 60

COLORS = {
    "red": (222, 58, 58),
    "blue": (54, 117, 222),
    "green": (60, 170, 91),
    "yellow": (237, 198, 62),
    "wild": (38, 38, 45),
    "white": (246, 246, 238),
    "black": (20, 22, 28),
    "table": (29, 111, 82),
    "table_dark": (18, 77, 58),
    "panel": (28, 32, 42),
    "panel_light": (46, 52, 66),
    "gold": (255, 210, 77),
}

CARD_WIDTH = 82
CARD_HEIGHT = 124
CARD_RADIUS = 12

DIFFICULTIES = ("Easy", "Medium", "Hard")
RESOLUTIONS = ((960, 540), (1280, 720), (1600, 900), (1920, 1080))


@dataclass(slots=True)
class RuleOptions:
    """Optional house rules supported by the game."""

    stack_draw_two: bool = False
    stack_draw_four: bool = False
    jump_in: bool = False
    seven_zero: bool = False
    force_play: bool = False
    draw_until_play: bool = False
    official_rules_mode: bool = True

    def apply_official_mode(self) -> None:
        if self.official_rules_mode:
            self.stack_draw_two = False
            self.stack_draw_four = False
            self.jump_in = False
            self.seven_zero = False
            self.force_play = False
            self.draw_until_play = False


@dataclass(slots=True)
class UserSettings:
    """User configurable settings."""

    width: int = DEFAULT_WIDTH
    height: int = DEFAULT_HEIGHT
    fullscreen: bool = False
    music_volume: float = 0.35
    sfx_volume: float = 0.65
    muted: bool = False
    show_fps: bool = False
    difficulty: str = "Medium"
    rules: RuleOptions = field(default_factory=RuleOptions)

    @property
    def resolution(self) -> tuple[int, int]:
        return self.width, self.height


@dataclass(slots=True)
class Statistics:
    """Long-term game statistics."""

    games_played: int = 0
    wins: int = 0
    losses: int = 0
    cards_played: int = 0
    uno_calls: int = 0
    total_game_time: float = 0.0

    @property
    def win_rate(self) -> float:
        if self.games_played == 0:
            return 0.0
        return self.wins / self.games_played * 100.0

    @property
    def average_game_time(self) -> float:
        if self.games_played == 0:
            return 0.0
        return self.total_game_time / self.games_played


def _read_json(path: Path) -> dict[str, Any]:
    try:
        if path.exists():
            with path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
                if isinstance(data, dict):
                    return data
    except (OSError, json.JSONDecodeError):
        return {}
    return {}


def load_settings() -> UserSettings:
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    data = _read_json(SETTINGS_FILE)
    rules_data = data.get("rules", {})
    if not isinstance(rules_data, dict):
        rules_data = {}
    rule_fields = RuleOptions.__dataclass_fields__
    rules = RuleOptions(
        **{key: bool(value) for key, value in rules_data.items() if key in rule_fields}
    )
    settings = UserSettings()
    for key, value in data.items():
        if key == "rules":
            continue
        if key in UserSettings.__dataclass_fields__:
            setattr(settings, key, value)
    settings.rules = rules
    if settings.difficulty not in DIFFICULTIES:
        settings.difficulty = "Medium"
    settings.width = int(settings.width)
    settings.height = int(settings.height)
    settings.music_volume = max(0.0, min(1.0, float(settings.music_volume)))
    settings.sfx_volume = max(0.0, min(1.0, float(settings.sfx_volume)))
    settings.rules.apply_official_mode()
    return settings


def save_settings(settings: UserSettings) -> None:
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    data = asdict(settings)
    with SETTINGS_FILE.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)


def load_statistics() -> Statistics:
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    data = _read_json(STATS_FILE)
    stats = Statistics()
    for key, value in data.items():
        if key in Statistics.__dataclass_fields__:
            setattr(stats, key, value)
    return stats


def save_statistics(stats: Statistics) -> None:
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    with STATS_FILE.open("w", encoding="utf-8") as handle:
        json.dump(asdict(stats), handle, indent=2)
