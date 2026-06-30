"""Official UNO deck and draw/discard piles."""

from __future__ import annotations

import random

from card import ACTION_RANKS, NUMBER_RANKS, PLAY_COLORS, WILD_RANKS, Card, Color, Rank


class Deck:
    """A full 108-card UNO deck."""

    def __init__(self) -> None:
        self.draw_pile: list[Card] = []
        self.discard_pile: list[Card] = []
        self._next_uid = 0
        self.reset()

    def reset(self) -> None:
        self.draw_pile = self._build_deck()
        self.discard_pile = []
        random.shuffle(self.draw_pile)

    def _new_card(self, color: Color, rank: Rank) -> Card:
        self._next_uid += 1
        return Card(color, rank, self._next_uid)

    def _build_deck(self) -> list[Card]:
        cards: list[Card] = []
        for color in PLAY_COLORS:
            cards.append(self._new_card(color, Rank.ZERO))
            for rank in NUMBER_RANKS[1:] + ACTION_RANKS:
                cards.append(self._new_card(color, rank))
                cards.append(self._new_card(color, rank))
        for rank in WILD_RANKS:
            for _ in range(4):
                cards.append(self._new_card(Color.WILD, rank))
        return cards

    def draw(self, count: int = 1) -> list[Card]:
        drawn: list[Card] = []
        for _ in range(count):
            if not self.draw_pile:
                self.recycle_discard()
            if self.draw_pile:
                drawn.append(self.draw_pile.pop())
        return drawn

    def recycle_discard(self) -> None:
        if len(self.discard_pile) <= 1:
            return
        top = self.discard_pile.pop()
        self.draw_pile = self.discard_pile[:]
        self.discard_pile = [top]
        random.shuffle(self.draw_pile)

    def start_discard(self) -> Card:
        while True:
            if not self.draw_pile:
                self.reset()
            card = self.draw_pile.pop()
            self.discard_pile.append(card)
            if card.rank not in (Rank.WILD_DRAW_FOUR,):
                return card

    @property
    def top_discard(self) -> Card:
        return self.discard_pile[-1]
