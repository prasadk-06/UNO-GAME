"""UNO rules engine."""

from __future__ import annotations

import time
from dataclasses import dataclass

from ai import UnoAI
from card import PLAY_COLORS, Card, Color, Rank
from deck import Deck
from player import Player
from settings import RuleOptions, Statistics


@dataclass(slots=True)
class GameEvent:
    """Lightweight event for UI feedback."""

    message: str
    sound: str = ""


class UnoGame:
    """Stateful UNO match with official rules and optional house rules."""

    def __init__(
        self,
        player_names: list[str],
        ai_flags: list[bool],
        rules: RuleOptions,
        stats: Statistics,
        difficulty: str = "Medium",
    ) -> None:
        self.rules = rules
        self.rules.apply_official_mode()
        self.stats = stats
        self.deck = Deck()
        self.players = [
            Player(name=name, is_ai=is_ai)
            for name, is_ai in zip(player_names, ai_flags, strict=True)
        ]
        self.ai = UnoAI(difficulty)
        self.current_player = 0
        self.direction = 1
        self.active_color = Color.RED
        self.pending_draw = 0
        self.pending_rank: Rank | None = None
        self.awaiting_color_choice = False
        self.force_play_card: Card | None = None
        self.winner: Player | None = None
        self.events: list[GameEvent] = []
        self.started_at = time.monotonic()
        self.finished = False
        self.deal()

    def deal(self) -> None:
        for _ in range(7):
            for player in self.players:
                player.add_cards(self.deck.draw())
        top = self.deck.start_discard()
        self.active_color = Color.RED if top.color == Color.WILD else top.color
        if top.rank == Rank.SKIP:
            self._advance(1)
        elif top.rank == Rank.REVERSE:
            self.direction *= -1
            if len(self.players) == 2:
                self._advance(1)
        elif top.rank == Rank.DRAW_TWO:
            self.pending_draw = 2
            self.pending_rank = Rank.DRAW_TWO
        elif top.rank == Rank.WILD:
            self.active_color = Color.RED

    @property
    def player(self) -> Player:
        return self.players[self.current_player]

    @property
    def top_card(self) -> Card:
        return self.deck.top_discard

    def playable_cards(self, player: Player | None = None) -> list[Card]:
        player = player or self.player
        if self.force_play_card and player is self.player:
            return [self.force_play_card]
        return [
            card
            for card in player.hand
            if self.can_play(card, player, enforce_draw_penalty=True)
        ]

    def can_play(
        self,
        card: Card,
        player: Player | None = None,
        enforce_draw_penalty: bool = True,
    ) -> bool:
        player = player or self.player
        if card not in player.hand:
            return False
        if self.pending_draw and enforce_draw_penalty:
            if self.pending_rank == Rank.DRAW_TWO and self.rules.stack_draw_two:
                return card.rank == Rank.DRAW_TWO
            if self.pending_rank == Rank.WILD_DRAW_FOUR and self.rules.stack_draw_four:
                return card.rank == Rank.WILD_DRAW_FOUR
            return False
        if card.rank == Rank.WILD_DRAW_FOUR and self._has_non_wild_match(player):
            return not self.rules.official_rules_mode
        return card.matches(self.top_card, self.active_color)

    def play_card(
        self,
        card: Card,
        chosen_color: Color | None = None,
        player_index: int | None = None,
        called_uno: bool = False,
    ) -> bool:
        index = self.current_player if player_index is None else player_index
        player = self.players[index]
        if index != self.current_player and not self._can_jump_in(index, card):
            self.events.append(GameEvent("It is not that player's turn."))
            return False
        if not self.can_play(card, player):
            self.events.append(GameEvent("That card cannot be played."))
            return False

        if index != self.current_player:
            self.current_player = index
            self.events.append(GameEvent(f"{player.name} jumped in.", "play"))

        player.remove_card(card)
        self.deck.discard_pile.append(card)
        self.stats.cards_played += 1
        if called_uno:
            self.call_uno(player)
        self.active_color = chosen_color or (card.color if card.color != Color.WILD else Color.RED)
        if card.color == Color.WILD:
            self.awaiting_color_choice = chosen_color is None
            if self.awaiting_color_choice:
                return True
        self._after_card_play(card, player)
        return True

    def finish_color_choice(self, color: Color) -> None:
        if color not in PLAY_COLORS:
            color = Color.RED
        self.active_color = color
        self.awaiting_color_choice = False
        self._after_card_play(self.top_card, self.player)

    def _after_card_play(self, card: Card, player: Player) -> None:
        self.events.append(GameEvent(f"{player.name} played {card.display}.", "play"))
        self.force_play_card = None
        if len(player.hand) == 1 and not player.called_uno:
            if player.is_ai:
                self.call_uno(player)
            else:
                self.events.append(GameEvent(f"{player.name} must call UNO!"))
        if not player.hand:
            self._finish_game(player)
            return

        skip_steps = 1
        if card.rank == Rank.REVERSE:
            self.direction *= -1
            if len(self.players) == 2:
                skip_steps = 2
        elif card.rank == Rank.SKIP:
            skip_steps = 2
        elif card.rank == Rank.DRAW_TWO:
            self.pending_draw += 2
            self.pending_rank = Rank.DRAW_TWO
        elif card.rank == Rank.WILD_DRAW_FOUR:
            self.pending_draw += 4
            self.pending_rank = Rank.WILD_DRAW_FOUR
        if self.rules.seven_zero and card.rank in (Rank.SEVEN, Rank.ZERO):
            self._apply_seven_zero(card)
        self._advance(skip_steps)

    def draw_for_current_player(self) -> list[Card]:
        player = self.player
        if self.pending_draw:
            cards = self.deck.draw(self.pending_draw)
            player.add_cards(cards)
            self.events.append(
                GameEvent(f"{player.name} drew {len(cards)} penalty cards.", "draw")
            )
            self.pending_draw = 0
            self.pending_rank = None
            self._advance(1)
            return cards

        drawn: list[Card] = []
        while True:
            cards = self.deck.draw()
            if not cards:
                break
            card = cards[0]
            player.add_card(card)
            drawn.append(card)
            self.events.append(GameEvent(f"{player.name} drew a card.", "draw"))
            if self.rules.force_play and self.can_play(card, player, False):
                self.force_play_card = card
                break
            if not self.rules.draw_until_play:
                break
            if self.can_play(card, player, False):
                break
        if not self.force_play_card:
            self._advance(1)
        return drawn

    def call_uno(self, player: Player | None = None) -> None:
        player = player or self.player
        if len(player.hand) in (1, 2):
            player.called_uno = True
            self.stats.uno_calls += 1
            self.events.append(GameEvent(f"{player.name} called UNO!", "button"))

    def challenge_uno(self) -> bool:
        for player in self.players:
            if len(player.hand) == 1 and not player.called_uno:
                player.add_cards(self.deck.draw(2))
                self.events.append(
                    GameEvent(f"{player.name} forgot UNO and drew 2.", "draw")
                )
                return True
        self.events.append(GameEvent("No missed UNO call found."))
        return False

    def update_ai_turn(self) -> None:
        player = self.player
        if not player.is_ai or self.awaiting_color_choice or self.finished:
            return
        playable = self.playable_cards(player)
        chosen = self.ai.choose_card(player, playable, self.active_color, self.pending_draw)
        if chosen is None:
            self.draw_for_current_player()
            return
        color = self.ai.choose_color(player) if chosen.color == Color.WILD else chosen.color
        self.play_card(chosen, color, called_uno=len(player.hand) == 2)

    def _advance(self, steps: int) -> None:
        for _ in range(steps):
            self.current_player = (self.current_player + self.direction) % len(self.players)

    def _has_non_wild_match(self, player: Player) -> bool:
        return any(
            not card.is_wild and card.matches(self.top_card, self.active_color)
            for card in player.hand
        )

    def _can_jump_in(self, index: int, card: Card) -> bool:
        if not self.rules.jump_in:
            return False
        return card in self.players[index].hand and card.rank == self.top_card.rank

    def _apply_seven_zero(self, card: Card) -> None:
        if card.rank == Rank.ZERO:
            hands = [player.hand for player in self.players]
            rotated = hands[-self.direction :] + hands[: -self.direction]
            for player, hand in zip(self.players, rotated, strict=True):
                player.hand = hand
        elif card.rank == Rank.SEVEN:
            next_index = (self.current_player + self.direction) % len(self.players)
            self.player.hand, self.players[next_index].hand = (
                self.players[next_index].hand,
                self.player.hand,
            )

    def _finish_game(self, winner: Player) -> None:
        self.winner = winner
        self.finished = True
        self.stats.games_played += 1
        if not winner.is_ai:
            self.stats.wins += 1
            sound = "win"
        else:
            self.stats.losses += 1
            sound = "lose"
        self.stats.total_game_time += time.monotonic() - self.started_at
        self.events.append(GameEvent(f"{winner.name} wins!", sound))
