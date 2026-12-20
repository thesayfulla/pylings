import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG_FILE = "pylings.toml"
REQUIRED_FIELDS = ("name", "level", "path", "solution")
MAX_SUGGESTIONS = 8


class Level(StrEnum):
    WARM_UP = "warm-up"
    MIDDLE = "middle"
    MIDDLE_PLUS = "middle+"
    SENIOR = "senior"
    STAFF = "staff"

    @property
    def label(self) -> str:
        return self.value.capitalize()


class Mode(StrEnum):
    TEST = "test"
    REVIEW = "review"


class CatalogError(Exception):
    pass


@dataclass(frozen=True)
class Exercise:
    index: int
    name: str
    level: Level
    path: str
    solution: str
    hints: tuple[str, ...]
    mode: Mode = Mode.TEST
    test: str | None = None
    topic: str = ""

    @property
    def number(self) -> int:
        return self.index + 1

    @property
    def is_review(self) -> bool:
        return self.mode == Mode.REVIEW

    @property
    def is_warmup(self) -> bool:
        return self.level == Level.WARM_UP

    @property
    def watched_files(self) -> list[str]:
        return [path for path in (self.path, self.test) if path]


def load(root: Path | str = ROOT) -> list[Exercise]:
    catalog_path = Path(root) / CATALOG_FILE
    exercises = []
    seen_names = set()
    for index, entry in enumerate(_read_entries(catalog_path)):
        _validate(entry, index, Path(root), seen_names)
        seen_names.add(entry["name"])
        exercises.append(_build_exercise(entry, index))
    if not exercises:
        raise CatalogError(f"{catalog_path} lists no exercises")
    return exercises


def _read_entries(catalog_path: Path) -> list[dict]:
    try:
        data = tomllib.loads(catalog_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CatalogError(f"{catalog_path} not found. Run pylings from the repository root.") from None
    except tomllib.TOMLDecodeError as error:
        raise CatalogError(f"{catalog_path}: {error}") from error
    return data.get("exercises", [])


def _validate(entry: dict, index: int, root: Path, seen_names: set[str]) -> None:
    for field in REQUIRED_FIELDS:
        if field not in entry:
            raise CatalogError(f"exercise #{index + 1} is missing the {field!r} field")
    problems = _find_problems(entry, root, seen_names)
    if problems:
        raise CatalogError(f"{entry['name']}: " + "; ".join(problems))


def _find_problems(entry: dict, root: Path, seen_names: set[str]) -> list[str]:
    level, mode, test = entry["level"], entry.get("mode", Mode.TEST), entry.get("test")
    problems = []
    if entry["name"] in seen_names:
        problems.append("duplicate name")
    if level not in Level:
        problems.append(f"unknown level {level!r}")
    if mode not in Mode:
        problems.append(f"unknown mode {mode!r}")
    if mode == Mode.TEST and not test:
        problems.append("test mode needs a `test` file")
    for path in (entry["path"], entry["solution"], test):
        if path and not (root / path).is_file():
            problems.append(f"missing file {path}")
    return problems


def _build_exercise(entry: dict, index: int) -> Exercise:
    return Exercise(
        index=index,
        name=entry["name"],
        level=Level(entry["level"]),
        path=entry["path"],
        solution=entry["solution"],
        hints=tuple(entry.get("hints", ())),
        mode=Mode(entry.get("mode", Mode.TEST)),
        test=entry.get("test"),
        topic=entry.get("topic", ""),
    )


def find(exercises: Sequence[Exercise], query: str) -> Exercise:
    matches = [ex for ex in exercises if ex.name == query]
    matches = matches or [ex for ex in exercises if ex.name.startswith(query)]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise LookupError(f"no exercise called {query!r}. Try `python3 -m pylings list`.")
    suggestions = ", ".join(ex.name for ex in matches[:MAX_SUGGESTIONS])
    ellipsis = ", ..." if len(matches) > MAX_SUGGESTIONS else ""
    raise LookupError(f"{query!r} is ambiguous: {suggestions}{ellipsis}")
