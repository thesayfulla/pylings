from abc import ABC, abstractmethod
from pathlib import Path

from . import runner, ui
from .catalog import Exercise, Mode
from .report import Result, Status
from .session import Session
from .terminal import dim, green, red

FAILURE_LABELS = {
    Status.NOT_STARTED: "not started",
    Status.ERROR: "crashes",
    Status.TIMEOUT: "timed out",
}


class Workflow(ABC):
    completed_by_hand: bool

    @abstractmethod
    def run(self, ex: Exercise, root: Path) -> Result | None: ...

    @abstractmethod
    def summary(self, ex: Exercise, result: Result | None, done: bool) -> str: ...

    @abstractmethod
    def check(self, ex: Exercise, session: Session) -> bool: ...

    @abstractmethod
    def dev_check(self, ex: Exercise, session: Session) -> bool: ...


class TestWorkflow(Workflow):
    completed_by_hand = False

    def run(self, ex: Exercise, root: Path) -> Result:
        return runner.run(ex, root)

    def summary(self, ex: Exercise, result: Result, done: bool) -> str:
        return ui.result_summary(ex, result)

    def check(self, ex: Exercise, session: Session) -> bool:
        result = self.run(ex, session.root)
        if result.passed:
            session.state.mark_done(ex)
            print(ui.check_row(green("✓"), ex))
        else:
            session.state.mark_pending(ex)
            label = FAILURE_LABELS.get(result.status, f"{result.broken} failing")
            print(ui.check_row(red("✗"), ex, dim(label)))
        return result.passed

    def dev_check(self, ex: Exercise, session: Session) -> bool:
        stub = self.run(ex, session.root)
        solution = runner.run_solution(ex, session.root)
        if solution.passed and not stub.passed:
            print(ui.check_row(green("✓"), ex, f"stub {stub.status}, solution {solution.ran} tests pass"))
            return True

        self._print_dev_problem(ex, stub, solution)
        return False

    def _print_dev_problem(self, ex: Exercise, stub: Result, solution: Result) -> None:
        print(ui.check_row(red("✗"), ex, f"stub {stub.status}, solution {solution.status}"))
        if not solution.passed:
            print(solution.detail)
        if stub.passed:
            print("    the unsolved exercise already passes its tests")


class ReviewWorkflow(Workflow):
    completed_by_hand = True

    def run(self, ex: Exercise, root: Path) -> None:
        return None

    def summary(self, ex: Exercise, result: None, done: bool) -> str:
        return ui.review_summary(ex, done)

    def check(self, ex: Exercise, session: Session) -> bool:
        mark = green("✓") if session.state.is_done(ex) else dim("·")
        print(ui.check_row(mark, ex, dim("code review: marked by hand")))
        return True

    def dev_check(self, ex: Exercise, session: Session) -> bool:
        print(ui.check_row(dim("-"), ex, dim("review: nothing to run")))
        return True


WORKFLOWS: dict[Mode, Workflow] = {
    Mode.TEST: TestWorkflow(),
    Mode.REVIEW: ReviewWorkflow(),
}


def workflow_for(ex: Exercise) -> Workflow:
    return WORKFLOWS[ex.mode]
