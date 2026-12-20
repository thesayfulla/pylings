import os
import shutil
import sys
from collections.abc import Callable

MIN_WIDTH, MAX_WIDTH = 40, 120
FALLBACK_SIZE = (100, 30)
CLEAR_SCREEN = "\x1b[2J\x1b[H"


def _supports_colour() -> bool:
    if os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb":
        return False
    return sys.stdout.isatty()


COLOUR = _supports_colour()


def _style(code: int) -> Callable[[object], str]:
    def apply(text: object) -> str:
        return f"\x1b[{code}m{text}\x1b[0m" if COLOUR else str(text)

    return apply


bold = _style(1)
dim = _style(2)
red = _style(31)
green = _style(32)
yellow = _style(33)
blue = _style(34)
cyan = _style(36)


def clear() -> None:
    print(CLEAR_SCREEN if COLOUR else "\n\n", end="", flush=True)


def width() -> int:
    columns = shutil.get_terminal_size(FALLBACK_SIZE).columns
    return max(MIN_WIDTH, min(columns, MAX_WIDTH))


def rule() -> str:
    return dim("─" * width())
