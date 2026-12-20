from abc import ABC, abstractmethod
from argparse import ArgumentParser, Namespace

from . import actions, terminal, ui
from .session import Session
from .watch import watch
from .workflows import workflow_for

PROGRAM = "python3 -m pylings"
SUCCESS, FAILURE, USAGE_ERROR = 0, 1, 2


class Command(ABC):
    name: str
    help: str

    def add_arguments(self, parser: ArgumentParser) -> None:
        pass

    @abstractmethod
    def execute(self, args: Namespace, session: Session) -> int: ...


class WatchCommand(Command):
    name = "watch"
    help = "watch mode (the default)"

    def execute(self, args: Namespace, session: Session) -> int:
        watch(session)
        return SUCCESS


class RunCommand(Command):
    name = "run"
    help = "run one exercise's tests once"

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("name", nargs="?", help="exercise name or unique prefix (default: current)")
        parser.add_argument("-v", "--verbose", action="store_true", help="print the full unittest output")

    def execute(self, args: Namespace, session: Session) -> int:
        ex = session.find_or_current(args.name)
        result = workflow_for(ex).run(ex, session.root)
        if result is None:
            print(f"{ex.name} is a code review exercise: read {ex.path}, then `{PROGRAM} done {ex.name}`.")
            return SUCCESS

        print(f"{terminal.bold(ex.name)} {ui.level_tag(ex.level)}  {ex.path}\n")
        print(result.output.rstrip() if args.verbose else ui.result_summary(ex, result))
        if not result.passed:
            return FAILURE

        session.state.mark_done(ex)
        session.state.save()
        return SUCCESS


class HintCommand(Command):
    name = "hint"
    help = "show the next hint"

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("name", nargs="?")
        parser.add_argument("--all", action="store_true", help="show every hint at once")

    def execute(self, args: Namespace, session: Session) -> int:
        ex = session.find_or_current(args.name)
        if not ex.hints:
            print(f"{ex.name} has no hints.")
            return SUCCESS

        shown = len(ex.hints) if args.all else session.state.reveal_hint(ex)
        session.state.save()
        print(ui.hints_block(ex, shown, more=f"run `{PROGRAM} hint {ex.name}` again"))
        return SUCCESS


class ListCommand(Command):
    name = "list"
    help = "list exercises and progress"

    def execute(self, args: Namespace, session: Session) -> int:
        print(ui.exercise_list(session))
        return SUCCESS


class CheckAllCommand(Command):
    name = "check-all"
    help = "run every exercise and update progress"

    def execute(self, args: Namespace, session: Session) -> int:
        return SUCCESS if actions.check_all(session) else FAILURE


class ResetCommand(Command):
    name = "reset"
    help = "restore an exercise file from git"

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("name")

    def execute(self, args: Namespace, session: Session) -> int:
        ex = session.find(args.name)
        try:
            actions.reset(session, ex)
        except actions.ResetError as error:
            print(terminal.red(error))
            return FAILURE
        print(terminal.green(ui.reset_message(ex)))
        return SUCCESS


class DoneCommand(Command):
    name = "done"
    help = "mark a code review exercise as done"

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("name")

    def execute(self, args: Namespace, session: Session) -> int:
        ex = session.find(args.name)
        if not workflow_for(ex).completed_by_hand:
            print(f"{ex.name} is done when its tests pass: `{PROGRAM} run {ex.name}`.")
            return FAILURE

        session.state.mark_done(ex)
        session.state.save()
        print(terminal.green(f"✓ {ex.name} marked done. Answer key: {ex.solution}"))
        return SUCCESS


class SolutionCommand(Command):
    name = "solution"
    help = "print the path of the reference solution"

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("name")
        parser.add_argument("--force", action="store_true", help="show it even if you haven't finished")

    def execute(self, args: Namespace, session: Session) -> int:
        ex = session.find(args.name)
        if not session.state.is_done(ex) and not args.force:
            print(terminal.yellow(f"Finish {ex.name} first, or add --force if you're really stuck."))
            return FAILURE
        print(ex.solution)
        return SUCCESS


class DevCheckCommand(Command):
    name = "dev-check"
    help = "maintainers: stubs fail, solutions pass"

    def execute(self, args: Namespace, session: Session) -> int:
        return SUCCESS if actions.dev_check(session) else FAILURE


DEFAULT_COMMAND = WatchCommand()
COMMANDS: tuple[Command, ...] = (
    DEFAULT_COMMAND,
    RunCommand(),
    HintCommand(),
    ListCommand(),
    CheckAllCommand(),
    ResetCommand(),
    DoneCommand(),
    SolutionCommand(),
    DevCheckCommand(),
)
