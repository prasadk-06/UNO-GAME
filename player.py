"""Player state."""

from __future__ import annotations

from dataclasses import dataclass, field

from card import Card


@dataclass(slots=True)
class Player:
    """Human or AI player."""

    name: str
    is_ai: bool = False
    hand: list[Card] = field(default_factory=list)
    called_uno: bool = False

    def add_card(self, card: Card) -> None:
        self.hand.append(card)
        if len(self.hand) != 1:
            self.called_uno = False

    def add_cards(self, cards: list[Card]) -> None:
        self.hand.extend(cards)
        if len(self.hand) != 1:
            self.called_uno = False

    def remove_card(self, card: Card) -> None:
        self.hand.remove(card)
        if len(self.hand) != 1:
            self.called_uno = False

    def sort_hand(self) -> None:
        order = {"red": 0, "blue": 1, "green": 2, "yellow": 3, "wild": 4}
        self.hand.sort(key=lambda card: (order[card.color.value], card.rank.value))
