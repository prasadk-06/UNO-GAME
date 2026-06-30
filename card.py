"""UNO card model."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Color(StrEnum):
    RED = "red"
    BLUE = "blue"
    GREEN = "green"
    YELLOW = "yellow"
    WILD = "wild"


class Rank(StrEnum):
    ZERO = "0"
    ONE = "1"
    TWO = "2"
    THREE = "3"
    FOUR = "4"
    FIVE = "5"
    SIX = "6"
    SEVEN = "7"
    EIGHT = "8"
    NINE = "9"
    SKIP = "Skip"
    REVERSE = "Reverse"
    DRAW_TWO = "+2"
    WILD = "Wild"
    WILD_DRAW_FOUR = "+4"


NUMBER_RANKS = (
    Rank.ZERO,
    Rank.ONE,
    Rank.TWO,
    Rank.THREE,
    Rank.FOUR,
    Rank.FIVE,
    Rank.SIX,
    Rank.SEVEN,
    Rank.EIGHT,
    Rank.NINE,
)

ACTION_RANKS = (Rank.SKIP, Rank.REVERSE, Rank.DRAW_TWO)
WILD_RANKS = (Rank.WILD, Rank.WILD_DRAW_FOUR)
COLORED_RANKS = NUMBER_RANKS + ACTION_RANKS
PLAY_COLORS = (Color.RED, Color.BLUE, Color.GREEN, Color.YELLOW)


@dataclass(frozen=True, slots=True)
class Card:
    """Immutable UNO card."""

    color: Color
    rank: Rank
    uid: int

    @property
    def is_wild(self) -> bool:
        return self.color == Color.WILD

    @property
    def is_action(self) -> bool:
        return self.rank in ACTION_RANKS or self.rank in WILD_RANKS

    @property
    def draw_amount(self) -> int:
        if self.rank == Rank.DRAW_TWO:
            return 2
        if self.rank == Rank.WILD_DRAW_FOUR:
            return 4
        return 0

    @property
    def display(self) -> str:
        return self.rank.value

    def matches(self, top_card: Card, active_color: Color) -> bool:
        if self.is_wild:
            return True
        return self.color == active_color or self.rank == top_card.rank
