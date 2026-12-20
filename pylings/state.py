import json
import os
from collections.abc import Sequence
from pathlib import Path

from .catalog import Exercise

STATE_FILE = ".pylings-state.json"


class State:
    def __init__(self, root: Path | str):
        self.path = Path(root) / STATE_FILE
        saved = self._read_or_start_fresh()
        self.done: set[str] = set(saved.get("done", []))
        self.hints_shown: dict[str, int] = dict(saved.get("hints_shown", {}))
        self.current: str | None = saved.get("current")

    def _read_or_start_fresh(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}

    def save(self) -> None:
        data = {"done": sorted(self.done), "hints_shown": self.hints_shown, "current": self.current}
        self._write_atomically(json.dumps(data, indent=2) + "\n")

    def _write_atomically(self, text: str) -> None:
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(text, encoding="utf-8")
        os.replace(temporary, self.path)

    def is_done(self, ex: Exercise) -> bool:
        return ex.name in self.done

    def mark_done(self, ex: Exercise) -> None:
        self.done.add(ex.name)

    def mark_pending(self, ex: Exercise) -> None:
        self.done.discard(ex.name)

    def forget(self, ex: Exercise) -> None:
        self.mark_pending(ex)
        self.hints_shown.pop(ex.name, None)

    def count_done(self, exercises: Sequence[Exercise]) -> int:
        return sum(self.is_done(ex) for ex in exercises)

    def current_exercise(self, exercises: Sequence[Exercise]) -> Exercise | None:
        pending = [ex for ex in exercises if not self.is_done(ex)]
        selected = next((ex for ex in pending if ex.name == self.current), None)
        return selected or next(iter(pending), None)

    def advance(self, exercises: Sequence[Exercise], after: Exercise) -> Exercise | None:
        following = after.index + 1
        rotation = [*exercises[following:], *exercises[:following]]
        upcoming = next((ex for ex in rotation if not self.is_done(ex)), None)
        self.current = upcoming.name if upcoming else None
        return upcoming

    def hints_for(self, ex: Exercise) -> int:
        return self.hints_shown.get(ex.name, 0)

    def reveal_hint(self, ex: Exercise) -> int:
        shown = min(self.hints_for(ex) + 1, len(ex.hints))
        self.hints_shown[ex.name] = shown
        return shown
