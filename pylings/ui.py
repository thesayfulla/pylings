from itertools import groupby

from .catalog import Exercise, Level
from .report import Result, Status
from .session import Session
from .terminal import blue, bold, cyan, dim, green, red, rule, width, yellow

KEYS_HELP = "n next · h hint · r re-run · l list · c check all · x reset · s solution · q quit"
NEXT_EXERCISE_PROMPT = f"  Press {bold('n')} for the next exercise."
ALL_DONE = green(bold("🎉 Every exercise is done. Well played!"))

MIN_BAR_WIDTH = 10
BAR_LABEL_WIDTH = 30

LEVEL_COLOURS = {
    Level.WARM_UP: cyan,
    Level.MIDDLE: green,
    Level.MIDDLE_PLUS: yellow,
    Level.SENIOR: red,
    Level.STAFF: blue,
}


def level_tag(level: Level) -> str:
    return LEVEL_COLOURS[level](f"[{level.label}]")


def progress_bar(session: Session) -> str:
    done, total = session.done_count, session.total
    fraction = done / total
    bar_width = max(MIN_BAR_WIDTH, width() - BAR_LABEL_WIDTH)
    filled = round(bar_width * fraction)
    bar = green("█" * filled) + dim("░" * (bar_width - filled))
    return f"Progress {bar} {done}/{total} ({round(100 * fraction)}%)"


def exercise_list(session: Session) -> str:
    current = session.current
    lines = []
    for heading, group in groupby(session.exercises, key=_group_heading):
        lines += ["", bold(heading)]
        lines += [_exercise_row(ex, _progress_mark(ex, session, current)) for ex in group]
    lines += ["", progress_bar(session)]
    return "\n".join(lines)


def _group_heading(ex: Exercise) -> str:
    return f"{ex.level.label} · {ex.topic}" if ex.topic else ex.level.label


def _progress_mark(ex: Exercise, session: Session, current: Exercise | None) -> str:
    if session.state.is_done(ex):
        return green("✓")
    return yellow("▶") if ex == current else dim("·")


def _exercise_row(ex: Exercise, mark: str) -> str:
    review_note = dim("  (code review)") if ex.is_review else ""
    return f"  {mark} {ex.number:>3}  {ex.name:<26} {dim(ex.path)}{review_note}"


def check_row(mark: str, ex: Exercise, note: str = "") -> str:
    return f"  {mark} {ex.name:<28} {note}".rstrip()


def result_summary(ex: Exercise, result: Result) -> str:
    match result.status:
        case Status.PASS:
            return _passed_summary(ex, result)
        case Status.NOT_STARTED:
            waiting = f"· Not started yet: {result.broken} of {result.ran} tests are waiting for your code."
            return f"{yellow(waiting)}\n  Open {bold(ex.path)} and replace the `raise NotImplementedError` parts."
        case Status.TIMEOUT:
            return red(f"✗ {result.detail}")
        case Status.ERROR:
            return red(f"✗ {ex.path} crashed before the tests could run:") + f"\n\n{result.detail}"
        case Status.FAIL:
            return red(f"✗ {result.broken} of {result.ran} tests failing") + f"\n\n{result.detail}"


def _passed_summary(ex: Exercise, result: Result) -> str:
    lines = [green(bold(f"✓ All {result.ran} tests pass!"))]
    if not ex.is_warmup:
        lines.append("  Before moving on, answer the Discussion questions at the end of the spec.")
    lines.append(NEXT_EXERCISE_PROMPT)
    return "\n".join(lines)


def review_summary(ex: Exercise, done: bool) -> str:
    lines = [
        yellow("Code review exercise: no tests."),
        f"  Read {bold(ex.path)} and write down every bug you find:",
        "  what goes wrong, an input that triggers it, and the fix.",
    ]
    if done:
        lines += [green(f"\n✓ Marked done. Answer key: {ex.solution}"), NEXT_EXERCISE_PROMPT]
    else:
        lines.append(f"\n  When you're finished, press {bold('n')} to mark it done and see the answer key.")
    return "\n".join(lines)


def hints_block(ex: Exercise, shown: int, more: str = "press h") -> str:
    if not shown:
        return ""
    lines = [bold("Hints")]
    lines += [f"  {number}. {hint}" for number, hint in enumerate(ex.hints[:shown], 1)]
    remaining = len(ex.hints) - shown
    if remaining > 0:
        lines.append(dim(f"  ({remaining} more: {more})"))
    return "\n".join(lines)


def reset_message(ex: Exercise) -> str:
    return f"{ex.path} restored to the original."


def watch_screen(session: Session, ex: Exercise, summary: str, message: str) -> str:
    lines = [
        bold("pylings") + dim(" · Python interview trainer"),
        progress_bar(session),
        rule(),
        f"{bold(f'{ex.number}/{session.total}  {ex.name}')}  {level_tag(ex.level)}",
        f"Edit:  {cyan(ex.path)}",
        rule(),
        summary,
    ]
    hints = hints_block(ex, session.state.hints_for(ex))
    if hints:
        lines += [rule(), hints]
    lines.append(rule())
    if message:
        lines.append(message)
    lines.append(dim(KEYS_HELP))
    return "\n".join(lines)
