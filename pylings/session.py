from dataclasses import dataclass
from pathlib import Path

from . import catalog
from .catalog import Exercise
from .state import State


@dataclass(frozen=True)
class Session:
    root: Path
    exercises: list[Exercise]
    state: State

    @classmethod
    def open(cls, root: Path = catalog.ROOT) -> "Session":
        return cls(root, catalog.load(root), State(root))

    @property
    def total(self) -> int:
        return len(self.exercises)

    @property
    def done_count(self) -> int:
        return self.state.count_done(self.exercises)

    @property
    def current(self) -> Exercise | None:
        return self.state.current_exercise(self.exercises)

    def find(self, name: str) -> Exercise:
        return catalog.find(self.exercises, name)

    def find_or_current(self, name: str | None) -> Exercise:
        if name is not None:
            return self.find(name)
        if self.current is None:
            raise LookupError("every exercise is done; name one explicitly")
        return self.current

    def advance(self, after: Exercise) -> Exercise | None:
        return self.state.advance(self.exercises, after)
