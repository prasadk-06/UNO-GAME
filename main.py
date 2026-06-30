"""UNO entry point."""

from __future__ import annotations

from settings import load_settings, load_statistics
from ui import UnoApp


def main() -> None:
    settings = load_settings()
    stats = load_statistics()
    UnoApp(settings, stats).run()


if __name__ == "__main__":
    main()
