import subprocess

from . import ui
from .catalog import Exercise
from .session import Session
from .terminal import bold, green, red
from .workflows import workflow_for


class ResetError(Exception):
    pass


def check_all(session: Session) -> bool:
    print(bold("Checking every exercise...\n"))
    results = [workflow_for(ex).check(ex, session) for ex in session.exercises]
    session.state.save()
    print("\n" + ui.progress_bar(session))
    return all(results)


def dev_check(session: Session) -> bool:
    results = [workflow_for(ex).dev_check(ex, session) for ex in session.exercises]
    problems = results.count(False)
    print()
    print(red(f"dev-check: {problems} problem(s)") if problems else green("dev-check OK"))
    return problems == 0


def reset(session: Session, ex: Exercise) -> None:
    committed = subprocess.run(
        ["git", "show", f"HEAD:{ex.path}"],
        cwd=session.root,
        capture_output=True,
    )
    if committed.returncode != 0:
        raise ResetError(
            f"Can't reset {ex.path}: it isn't committed to git yet. Commit the original exercises first."
        )
    (session.root / ex.path).write_bytes(committed.stdout)
    session.state.forget(ex)
    session.state.save()
