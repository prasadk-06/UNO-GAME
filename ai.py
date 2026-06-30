"""Computer player strategy."""

from __future__ import annotations

from collections import Counter
from random import random

from card import PLAY_COLORS, Card, Color, Rank
from player import Player


class UnoAI:
    """Difficulty-aware AI that only sees its own hand and public state."""

    def __init__(self, difficulty: str = "Medium") -> None:
        self.difficulty = difficulty

    def choose_card(
        self,
        player: Player,
        playable: list[Card],
        active_color: Color,
        pending_draw: int,
    ) -> Card | None:
        if not playable:
            return None
        if self.difficulty == "Easy" and random() < 0.35:
            return playable[0]

        def score(card: Card) -> int:
            value = 0
            if card.color == active_color:
                value += 30
            if card.rank in (Rank.DRAW_TWO, Rank.SKIP, Rank.REVERSE):
                value += 18 if len(player.hand) <= 3 else 8
            if card.rank == Rank.WILD:
                value += 6 if len(player.hand) <= 3 else -10
            if card.rank == Rank.WILD_DRAW_FOUR:
                value += 35 if pending_draw or len(player.hand) <= 2 else -25
            if self.difficulty == "Hard":
                value += self._color_count(player, card.color) * 4
            return value

        return max(playable, key=score)

    def choose_color(self, player: Player) -> Color:
        counts = Counter(card.color for card in player.hand if card.color in PLAY_COLORS)
        if counts:
            return counts.most_common(1)[0][0]
        return Color.RED

    @staticmethod
    def _color_count(player: Player, color: Color) -> int:
        return sum(1 for card in player.hand if card.color == color)
