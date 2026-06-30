"""Pygame interface for UNO."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Callable

import pygame

from card import PLAY_COLORS, Card, Color
from game import UnoGame
from settings import (
    CARD_HEIGHT,
    CARD_RADIUS,
    CARD_WIDTH,
    COLORS,
    DIFFICULTIES,
    RESOLUTIONS,
    Statistics,
    UserSettings,
    save_settings,
    save_statistics,
)


@dataclass(slots=True)
class Button:
    rect: pygame.Rect
    text: str
    action: Callable[[], None]
    enabled: bool = True

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        mouse = pygame.mouse.get_pos()
        hover = self.rect.collidepoint(mouse) and self.enabled
        color = COLORS["gold"] if hover else COLORS["panel_light"]
        if not self.enabled:
            color = (70, 70, 76)
        pygame.draw.rect(screen, (0, 0, 0, 80), self.rect.move(4, 5), border_radius=8)
        pygame.draw.rect(screen, color, self.rect, border_radius=8)
        pygame.draw.rect(screen, COLORS["white"], self.rect, 2, border_radius=8)
        label = font.render(self.text, True, COLORS["black"] if hover else COLORS["white"])
        screen.blit(label, label.get_rect(center=self.rect.center))

    def click(self, pos: tuple[int, int]) -> bool:
        if self.enabled and self.rect.collidepoint(pos):
            self.action()
            return True
        return False


class SoundManager:
    """Sound wrapper with graceful fallback when the mixer is unavailable."""

    def __init__(self, settings: UserSettings) -> None:
        self.settings = settings
        self.ready = False
        try:
            pygame.mixer.init()
            self.ready = True
        except pygame.error:
            self.ready = False

    def play(self, name: str) -> None:
        if self.settings.muted or not self.ready:
            return
        # Deliberately silent fallback; real files can be dropped into assets/sounds.
        _ = name


class CardRenderer:
    """Generated card art cache."""

    def __init__(self) -> None:
        self.cache: dict[tuple[int, int, str, str, bool], pygame.Surface] = {}
        self.font_big: pygame.font.Font | None = None
        self.font_small: pygame.font.Font | None = None

    def draw_card(
        self,
        screen: pygame.Surface,
        card: Card | None,
        rect: pygame.Rect,
        hover: bool = False,
        back: bool = False,
    ) -> None:
        key = (rect.width, rect.height, card.color.value if card else "back",
               card.display if card else "", back)
        if key not in self.cache:
            self.cache[key] = self._make_card(rect.size, card, back)
        shadow = rect.move(5, 7)
        pygame.draw.rect(screen, (0, 0, 0, 80), shadow, border_radius=CARD_RADIUS)
        if hover:
            pygame.draw.rect(screen, COLORS["gold"], rect.inflate(10, 10), 3, CARD_RADIUS + 4)
        screen.blit(self.cache[key], rect)

    def _make_card(
        self,
        size: tuple[int, int],
        card: Card | None,
        back: bool,
    ) -> pygame.Surface:
        width, height = size
        surf = pygame.Surface(size, pygame.SRCALPHA)
        self.font_big = pygame.font.SysFont("arialblack", max(20, width // 3))
        self.font_small = pygame.font.SysFont("arial", max(13, width // 7), bold=True)
        pygame.draw.rect(surf, COLORS["white"], surf.get_rect(), border_radius=CARD_RADIUS)
        inner = pygame.Rect(5, 5, width - 10, height - 10)
        if back or card is None:
            pygame.draw.rect(surf, (35, 38, 48), inner, border_radius=CARD_RADIUS)
            pygame.draw.ellipse(surf, COLORS["red"], inner.inflate(-16, -28), 0)
            label = self.font_big.render("UNO", True, COLORS["gold"])
            surf.blit(label, label.get_rect(center=inner.center))
            return surf
        color = COLORS[card.color.value]
        pygame.draw.rect(surf, color, inner, border_radius=CARD_RADIUS)
        pygame.draw.ellipse(surf, COLORS["white"], inner.inflate(-14, -30), 0)
        text_color = COLORS["black"] if card.color == Color.YELLOW else COLORS["white"]
        main_color = COLORS["black"] if card.color == Color.YELLOW else color
        big = self.font_big.render(card.display, True, main_color)
        surf.blit(big, big.get_rect(center=inner.center))
        small = self.font_small.render(card.display, True, text_color)
        surf.blit(small, (12, 10))
        rotated = pygame.transform.rotate(small, 180)
        surf.blit(rotated, (width - rotated.get_width() - 12, height - rotated.get_height() - 10))
        if card.color == Color.WILD:
            quadrants = [COLORS[c.value] for c in PLAY_COLORS]
            center = inner.center
            for i, qcolor in enumerate(quadrants):
                pygame.draw.polygon(
                    surf,
                    qcolor,
                    [
                        center,
                        (center[0] + math.cos(i * math.pi / 2) * 30, center[1] + math.sin(i * math.pi / 2) * 30),
                        (center[0] + math.cos((i + 1) * math.pi / 2) * 30, center[1] + math.sin((i + 1) * math.pi / 2) * 30),
                    ],
                )
        return surf


class UnoApp:
    """Complete local UNO application."""

    def __init__(self, settings: UserSettings, stats: Statistics) -> None:
        pygame.init()
        self.settings = settings
        self.stats = stats
        flags = pygame.RESIZABLE | (pygame.FULLSCREEN if settings.fullscreen else 0)
        self.screen = pygame.display.set_mode(settings.resolution, flags)
        pygame.display.set_caption("UNO")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 22)
        self.small_font = pygame.font.SysFont("arial", 16)
        self.title_font = pygame.font.SysFont("arialblack", 58)
        self.card_renderer = CardRenderer()
        self.sound = SoundManager(settings)
        self.running = True
        self.screen_name = "menu"
        self.game: UnoGame | None = None
        self.buttons: list[Button] = []
        self.card_rects: list[tuple[pygame.Rect, Card]] = []
        self.message = ""
        self.message_until = 0.0
        self.ai_wait_until = 0.0
        self.paused = False
        self.selected_players = 4
        self.local_humans = 1

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            self._handle_events()
            self._update(dt)
            self._draw()
        save_settings(self.settings)
        save_statistics(self.stats)
        pygame.quit()

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.VIDEORESIZE and not self.settings.fullscreen:
                self.settings.width, self.settings.height = event.size
                self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
            elif event.type == pygame.KEYDOWN:
                self._key(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._click(event.pos)

    def _key(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            if self.screen_name == "game":
                self.paused = not self.paused
            elif self.screen_name != "menu":
                self.screen_name = "menu"
        if self.screen_name == "game" and self.game and not self.game.player.is_ai:
            if key == pygame.K_u:
                self.game.call_uno()
            elif key == pygame.K_d:
                self.game.draw_for_current_player()

    def _click(self, pos: tuple[int, int]) -> None:
        for button in self.buttons:
            if button.click(pos):
                self.sound.play("button")
                return
        if self.screen_name != "game" or not self.game or self.paused:
            return
        game = self.game
        if game.awaiting_color_choice:
            for color, rect in self._color_picker_rects():
                if rect.collidepoint(pos):
                    game.finish_color_choice(color)
                    self.sound.play("play")
                    return
        if game.player.is_ai:
            return
        for rect, card in self.card_rects:
            if rect.collidepoint(pos):
                if game.play_card(card, called_uno=len(game.player.hand) == 2 and game.player.called_uno):
                    self.sound.play("play")
                return

    def _update(self, dt: float) -> None:
        _ = dt
        if self.game:
            while self.game.events:
                event = self.game.events.pop(0)
                self.message = event.message
                self.message_until = time.monotonic() + 2.4
                if event.sound:
                    self.sound.play(event.sound)
            if self.screen_name == "game" and not self.paused and self.game.player.is_ai:
                if self.ai_wait_until == 0:
                    self.ai_wait_until = time.monotonic() + 0.7
                elif time.monotonic() >= self.ai_wait_until:
                    self.ai_wait_until = 0
                    self.game.update_ai_turn()
            else:
                self.ai_wait_until = 0

    def _draw(self) -> None:
        self.screen.fill(COLORS["table_dark"])
        self._draw_background()
        self.buttons = []
        if self.screen_name == "menu":
            self._draw_menu()
        elif self.screen_name == "settings":
            self._draw_settings()
        elif self.screen_name == "stats":
            self._draw_stats()
        elif self.screen_name == "game":
            self._draw_game()
        pygame.display.flip()

    def _draw_background(self) -> None:
        width, height = self.screen.get_size()
        pygame.draw.ellipse(self.screen, COLORS["table"], (-width // 6, height // 8, width * 4 // 3, height))
        pygame.draw.ellipse(self.screen, (24, 92, 68), (width // 5, height // 5, width * 3 // 5, height // 2), 4)

    def _draw_menu(self) -> None:
        width, height = self.screen.get_size()
        title = self.title_font.render("UNO", True, COLORS["gold"])
        self.screen.blit(title, title.get_rect(center=(width // 2, 105)))
        subtitle = self.font.render("Local Python Edition", True, COLORS["white"])
        self.screen.blit(subtitle, subtitle.get_rect(center=(width // 2, 160)))
        labels = [
            ("Single Player", lambda: self._start_game(1)),
            ("Human vs Human", lambda: self._start_game(4)),
            ("Settings", lambda: self._set_screen("settings")),
            ("Statistics", lambda: self._set_screen("stats")),
            ("Quit", self._quit),
        ]
        for i, (text, action) in enumerate(labels):
            rect = pygame.Rect(0, 0, 260, 48)
            rect.center = (width // 2, 245 + i * 62)
            self._add_button(rect, text, action)

    def _draw_settings(self) -> None:
        width, _ = self.screen.get_size()
        self._heading("Settings")
        y = 145
        self._setting_row("Difficulty", self.settings.difficulty, y, self._cycle_difficulty)
        y += 54
        self._setting_row("Resolution", f"{self.settings.width}x{self.settings.height}", y, self._cycle_resolution)
        y += 54
        self._setting_row("Fullscreen", "On" if self.settings.fullscreen else "Off", y, self._toggle_fullscreen)
        y += 54
        self._setting_row("Music Volume", f"{int(self.settings.music_volume * 100)}%", y, lambda: self._volume("music"))
        y += 54
        self._setting_row("SFX Volume", f"{int(self.settings.sfx_volume * 100)}%", y, lambda: self._volume("sfx"))
        y += 54
        self._setting_row("Mute", "On" if self.settings.muted else "Off", y, self._toggle_mute)
        y += 54
        self._setting_row("FPS Display", "On" if self.settings.show_fps else "Off", y, self._toggle_fps)
        y += 70
        for field in self.settings.rules.__dataclass_fields__:
            value = getattr(self.settings.rules, field)
            label = field.replace("_", " ").title()
            self._setting_row(label, "On" if value else "Off", y, lambda f=field: self._toggle_rule(f))
            y += 42
        self._add_button(pygame.Rect(width // 2 - 110, y + 15, 220, 44), "Back", lambda: self._set_screen("menu"))

    def _draw_stats(self) -> None:
        width, _ = self.screen.get_size()
        self._heading("Statistics")
        lines = [
            f"Games Played: {self.stats.games_played}",
            f"Wins: {self.stats.wins}",
            f"Losses: {self.stats.losses}",
            f"Win Rate: {self.stats.win_rate:.1f}%",
            f"Cards Played: {self.stats.cards_played}",
            f"UNO Calls: {self.stats.uno_calls}",
            f"Average Game Time: {self.stats.average_game_time / 60:.1f} min",
        ]
        for i, line in enumerate(lines):
            label = self.font.render(line, True, COLORS["white"])
            self.screen.blit(label, label.get_rect(center=(width // 2, 165 + i * 42)))
        self._add_button(pygame.Rect(width // 2 - 110, 510, 220, 44), "Back", lambda: self._set_screen("menu"))

    def _draw_game(self) -> None:
        if not self.game:
            return
        game = self.game
        width, height = self.screen.get_size()
        self.card_rects = []
        top_rect = pygame.Rect(width // 2 + 40, height // 2 - CARD_HEIGHT // 2, CARD_WIDTH, CARD_HEIGHT)
        draw_rect = pygame.Rect(width // 2 - 125, height // 2 - CARD_HEIGHT // 2, CARD_WIDTH, CARD_HEIGHT)
        self.card_renderer.draw_card(self.screen, None, draw_rect, back=True)
        self.card_renderer.draw_card(self.screen, game.top_card, top_rect)
        color_label = self.font.render(f"Color: {game.active_color.value.title()}", True, COLORS["white"])
        self.screen.blit(color_label, (width // 2 - 70, height // 2 + 80))
        if game.pending_draw:
            penalty = self.font.render(f"Penalty: +{game.pending_draw}", True, COLORS["gold"])
            self.screen.blit(penalty, penalty.get_rect(center=(width // 2, height // 2 - 95)))
        self._draw_players()
        self._draw_human_hand()
        self._game_buttons(draw_rect)
        if game.awaiting_color_choice:
            self._draw_color_picker()
        if self.paused:
            self._draw_pause()
        if game.finished:
            self._draw_winner()
        if time.monotonic() < self.message_until:
            self._toast(self.message)
        if self.settings.show_fps:
            fps = self.small_font.render(f"{self.clock.get_fps():.0f} FPS", True, COLORS["white"])
            self.screen.blit(fps, (10, 8))

    def _draw_players(self) -> None:
        if not self.game:
            return
        width, height = self.screen.get_size()
        spots = [(width // 2, 30), (25, height // 2 - 60), (width - 190, height // 2 - 60)]
        opponents = [p for p in self.game.players if p is not self.game.players[0]]
        for player, pos in zip(opponents, spots, strict=False):
            active = player is self.game.player
            text = f"{player.name}: {len(player.hand)}"
            label = self.font.render(text, True, COLORS["gold"] if active else COLORS["white"])
            self.screen.blit(label, pos)

    def _draw_human_hand(self) -> None:
        if not self.game:
            return
        player = self.game.player if not self.game.player.is_ai else self.game.players[0]
        width, height = self.screen.get_size()
        count = len(player.hand)
        spacing = min(CARD_WIDTH + 12, max(28, (width - 90) // max(1, count)))
        start = width // 2 - ((count - 1) * spacing + CARD_WIDTH) // 2
        playable = set(self.game.playable_cards(player)) if self.game.player is player else set()
        mouse = pygame.mouse.get_pos()
        for i, card in enumerate(player.hand):
            rect = pygame.Rect(start + i * spacing, height - CARD_HEIGHT - 24, CARD_WIDTH, CARD_HEIGHT)
            hover = rect.collidepoint(mouse) and card in playable
            if hover:
                rect.y -= 18
            self.card_renderer.draw_card(self.screen, card, rect, hover=card in playable)
            self.card_rects.append((rect, card))
        active = f"{player.name}'s turn" if self.game.player is player else f"{self.game.player.name}'s turn"
        label = self.font.render(active, True, COLORS["gold"])
        self.screen.blit(label, label.get_rect(center=(width // 2, height - CARD_HEIGHT - 48)))

    def _game_buttons(self, draw_rect: pygame.Rect) -> None:
        if not self.game:
            return
        width, _ = self.screen.get_size()
        human_turn = not self.game.player.is_ai and not self.game.finished
        self._add_button(draw_rect, "", self.game.draw_for_current_player, human_turn)
        self._add_button(pygame.Rect(22, 22, 110, 38), "Menu", lambda: self._set_screen("menu"))
        self._add_button(pygame.Rect(142, 22, 110, 38), "Pause", self._toggle_pause)
        self._add_button(pygame.Rect(width - 262, 22, 110, 38), "UNO", lambda: self.game.call_uno(), human_turn)
        self._add_button(pygame.Rect(width - 142, 22, 120, 38), "Challenge", self.game.challenge_uno, human_turn)

    def _draw_color_picker(self) -> None:
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        self.screen.blit(overlay, (0, 0))
        prompt = self.font.render("Choose a color", True, COLORS["white"])
        self.screen.blit(prompt, prompt.get_rect(center=(self.screen.get_width() // 2, 210)))
        for color, rect in self._color_picker_rects():
            pygame.draw.rect(self.screen, COLORS[color.value], rect, border_radius=8)
            pygame.draw.rect(self.screen, COLORS["white"], rect, 3, border_radius=8)

    def _color_picker_rects(self) -> list[tuple[Color, pygame.Rect]]:
        width = self.screen.get_width()
        return [
            (color, pygame.Rect(width // 2 - 170 + i * 90, 245, 72, 72))
            for i, color in enumerate(PLAY_COLORS)
        ]

    def _draw_pause(self) -> None:
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))
        self._toast("Paused")

    def _draw_winner(self) -> None:
        if not self.game or not self.game.winner:
            return
        width, height = self.screen.get_size()
        panel = pygame.Rect(width // 2 - 180, height // 2 - 95, 360, 190)
        pygame.draw.rect(self.screen, COLORS["panel"], panel, border_radius=8)
        text = self.title_font.render(f"{self.game.winner.name} Wins", True, COLORS["gold"])
        self.screen.blit(text, text.get_rect(center=(width // 2, height // 2 - 32)))
        self._add_button(pygame.Rect(width // 2 - 130, height // 2 + 35, 120, 42), "Restart", lambda: self._start_game(1))
        self._add_button(pygame.Rect(width // 2 + 10, height // 2 + 35, 120, 42), "Menu", lambda: self._set_screen("menu"))

    def _heading(self, text: str) -> None:
        width, _ = self.screen.get_size()
        label = self.title_font.render(text, True, COLORS["gold"])
        self.screen.blit(label, label.get_rect(center=(width // 2, 75)))

    def _setting_row(self, label: str, value: str, y: int, action: Callable[[], None]) -> None:
        width, _ = self.screen.get_size()
        text = self.font.render(label, True, COLORS["white"])
        self.screen.blit(text, (width // 2 - 260, y + 8))
        self._add_button(pygame.Rect(width // 2 + 40, y, 220, 38), value, action)

    def _add_button(
        self,
        rect: pygame.Rect,
        text: str,
        action: Callable[[], None],
        enabled: bool = True,
    ) -> None:
        button = Button(rect, text, action, enabled)
        if text:
            button.draw(self.screen, self.font)
        self.buttons.append(button)

    def _toast(self, text: str) -> None:
        if not text:
            return
        width, height = self.screen.get_size()
        label = self.font.render(text, True, COLORS["white"])
        rect = label.get_rect(center=(width // 2, height // 2 - 150)).inflate(36, 18)
        pygame.draw.rect(self.screen, COLORS["panel"], rect, border_radius=8)
        self.screen.blit(label, label.get_rect(center=rect.center))

    def _set_screen(self, name: str) -> None:
        if name == "menu" and self.game:
            save_statistics(self.stats)
        self.screen_name = name
        self.paused = False

    def _start_game(self, humans: int) -> None:
        if humans == 1:
            names = ["You", "AI 1", "AI 2", "AI 3"]
            flags = [False, True, True, True]
        else:
            names = ["Player 1", "Player 2", "Player 3", "Player 4"]
            flags = [False, False, False, False]
        self.game = UnoGame(names, flags, self.settings.rules, self.stats, self.settings.difficulty)
        self.screen_name = "game"
        self.message = "Game started"
        self.message_until = time.monotonic() + 1.5

    def _quit(self) -> None:
        self.running = False

    def _toggle_pause(self) -> None:
        self.paused = not self.paused

    def _cycle_difficulty(self) -> None:
        index = (DIFFICULTIES.index(self.settings.difficulty) + 1) % len(DIFFICULTIES)
        self.settings.difficulty = DIFFICULTIES[index]
        save_settings(self.settings)

    def _cycle_resolution(self) -> None:
        current = (self.settings.width, self.settings.height)
        index = (RESOLUTIONS.index(current) + 1) % len(RESOLUTIONS) if current in RESOLUTIONS else 1
        self.settings.width, self.settings.height = RESOLUTIONS[index]
        if not self.settings.fullscreen:
            self.screen = pygame.display.set_mode(self.settings.resolution, pygame.RESIZABLE)
        save_settings(self.settings)

    def _toggle_fullscreen(self) -> None:
        self.settings.fullscreen = not self.settings.fullscreen
        flags = pygame.FULLSCREEN if self.settings.fullscreen else pygame.RESIZABLE
        self.screen = pygame.display.set_mode(self.settings.resolution, flags)
        save_settings(self.settings)

    def _volume(self, channel: str) -> None:
        if channel == "music":
            self.settings.music_volume = (self.settings.music_volume + 0.1) % 1.1
        else:
            self.settings.sfx_volume = (self.settings.sfx_volume + 0.1) % 1.1
        save_settings(self.settings)

    def _toggle_mute(self) -> None:
        self.settings.muted = not self.settings.muted
        save_settings(self.settings)

    def _toggle_fps(self) -> None:
        self.settings.show_fps = not self.settings.show_fps
        save_settings(self.settings)

    def _toggle_rule(self, field: str) -> None:
        current = getattr(self.settings.rules, field)
        setattr(self.settings.rules, field, not current)
        if field == "official_rules_mode" and not current:
            self.settings.rules.apply_official_mode()
        elif field != "official_rules_mode" and getattr(self.settings.rules, field):
            self.settings.rules.official_rules_mode = False
        save_settings(self.settings)
