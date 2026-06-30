# UNO

A complete local UNO game for Windows, built with Python 3.12 and pygame-ce.

## Installation

```powershell
cd "E:\GitHubProjects\UNO GAME\UNO"
python -m pip install -r requirements.txt
python main.py
```

## Requirements

- Python 3.12+
- pygame-ce

## Controls

- Mouse: play cards, press buttons, choose wild colors.
- `U`: call UNO.
- `D`: draw a card.
- `Esc`: pause during a match or return from menus.

## Features

- Official 108-card UNO deck.
- Single player against 3 AI players.
- Local human game for 4 players.
- Skip, Reverse, Draw Two, Wild, and Wild Draw Four.
- Official mode plus optional house rules: stacking, jump-in, seven-zero, force play, and draw-until-play.
- UNO calls and missed-UNO challenge penalty.
- Resizable window, fullscreen option, generated card graphics, hover highlights, basic animations and effects.
- Settings and statistics saved under `save/`.
- Graceful fallback for missing sounds and assets.

## Project Structure

```text
UNO/
  main.py
  game.py
  deck.py
  player.py
  card.py
  ai.py
  ui.py
  settings.py
  assets/
    cards/
    fonts/
    sounds/
    backgrounds/
  save/
  requirements.txt
  README.md
```

## Future Improvements

- Online multiplayer.
- More card table themes.
- Recorded match replays.
- Custom sound packs.
