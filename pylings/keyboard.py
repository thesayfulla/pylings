import contextlib
import os
import select
import sys
from collections.abc import Iterator

POLL_SECONDS = 0.3


class TerminalKeyboard:
    def __init__(self):
        self._fd = sys.stdin.fileno()

    @contextlib.contextmanager
    def capture(self) -> Iterator[None]:
        import termios
        import tty

        original_settings = termios.tcgetattr(self._fd)
        try:
            tty.setcbreak(self._fd)
            yield
        finally:
            termios.tcsetattr(self._fd, termios.TCSADRAIN, original_settings)

    def poll_command(self) -> str | None:
        return self._read_key(POLL_SECONDS)

    def wait_for_answer(self) -> str:
        return self._read_key(timeout=None)

    def _read_key(self, timeout: float | None) -> str | None:
        ready, _, _ = select.select([self._fd], [], [], timeout)
        if not ready:
            return None
        data = os.read(self._fd, 1)
        if not data:
            raise EOFError
        return data.decode(errors="ignore").lower()


class LineKeyboard:
    EMPTY_LINE_COMMAND = "r"

    def capture(self) -> contextlib.AbstractContextManager:
        return contextlib.nullcontext()

    def poll_command(self) -> str:
        return self._read_first_letter("> ") or self.EMPTY_LINE_COMMAND

    def wait_for_answer(self) -> str:
        return self._read_first_letter()

    def _read_first_letter(self, prompt: str = "") -> str:
        return input(prompt).strip().lower()[:1]


Keyboard = TerminalKeyboard | LineKeyboard


def from_stdin() -> Keyboard:
    return TerminalKeyboard() if sys.stdin.isatty() else LineKeyboard()
