import contextlib
import time

from . import actions, keyboard, ui
from .catalog import Exercise
from .keyboard import Keyboard
from .report import Result
from .session import Session
from .terminal import clear, cyan, dim, green, red, yellow
from .workflows import Workflow, workflow_for

EDITOR_SAVE_GRACE_SECONDS = 0.05


class Watcher:
    def __init__(self, session: Session, exercise: Exercise, keys: Keyboard):
        self.session = session
        self.state = session.state
        self.exercise = exercise
        self.keyboard = keys
        self.result: Result | None = None
        self.message = ""
        self.running = True
        self.modified_times: dict[str, int] = {}
        self.commands = {
            "n": self.go_next,
            "h": self.show_hint,
            "r": self.run_exercise,
            "l": self.show_list,
            "c": self.check_all,
            "x": self.confirm_reset,
            "s": self.show_solution,
            "q": self.quit,
        }

    @property
    def workflow(self) -> Workflow:
        return workflow_for(self.exercise)

    def loop(self) -> None:
        self.run_exercise()
        with self.keyboard.capture(), contextlib.suppress(EOFError):
            while self.running:
                self.render()
                self.handle_next_event()

    def render(self) -> None:
        summary = self.workflow.summary(self.exercise, self.result, self.state.is_done(self.exercise))
        clear()
        print(ui.watch_screen(self.session, self.exercise, summary, self.message), flush=True)
        self.message = ""

    def handle_next_event(self) -> None:
        while (key := self.keyboard.poll_command()) is None:
            if self.files_changed():
                time.sleep(EDITOR_SAVE_GRACE_SECONDS)
                self.run_exercise()
                return
        if key in self.commands:
            self.commands[key]()

    def files_changed(self) -> bool:
        return self.read_modified_times() != self.modified_times

    def read_modified_times(self) -> dict[str, int]:
        modified_times = {}
        for path in self.exercise.watched_files:
            with contextlib.suppress(OSError):
                modified_times[path] = (self.session.root / path).stat().st_mtime_ns
        return modified_times

    def run_exercise(self) -> None:
        self.modified_times = self.read_modified_times()
        self.result = self.workflow.run(self.exercise, self.session.root)
        if self.result and self.result.passed and not self.state.is_done(self.exercise):
            self.complete_exercise()

    def complete_exercise(self) -> None:
        self.state.mark_done(self.exercise)
        self.state.current = self.exercise.name
        self.state.save()

    def go_next(self) -> None:
        if self.state.is_done(self.exercise):
            self.open_next_exercise()
        elif self.workflow.completed_by_hand:
            self.complete_exercise()
        else:
            self.message = yellow("Not done yet: the tests have to pass first.")

    def open_next_exercise(self) -> None:
        upcoming = self.session.advance(self.exercise)
        self.state.save()
        if upcoming is None:
            self.quit()
            return
        self.exercise = upcoming
        self.run_exercise()

    def show_hint(self) -> None:
        if not self.exercise.hints:
            self.message = dim("This exercise has no hints.")
        elif self.state.hints_for(self.exercise) >= len(self.exercise.hints):
            self.message = dim("No more hints. Re-read the spec and the failing test.")
        else:
            self.state.reveal_hint(self.exercise)
            self.state.save()

    def show_list(self) -> None:
        clear()
        print(ui.exercise_list(self.session))
        self.pause()

    def check_all(self) -> None:
        clear()
        actions.check_all(self.session)
        self.exercise = self.session.current or self.exercise
        self.pause()
        self.run_exercise()

    def pause(self) -> None:
        print("\n" + dim("Press any key to go back."), flush=True)
        self.keyboard.wait_for_answer()

    def confirm_reset(self) -> None:
        question = f"Reset {self.exercise.path} to the original? Your changes will be lost. [y/N] "
        print(yellow(f"\n{question}"), end="", flush=True)
        if self.keyboard.wait_for_answer() == "y":
            self.reset_exercise()
        else:
            self.message = dim("Reset cancelled.")

    def reset_exercise(self) -> None:
        try:
            actions.reset(self.session, self.exercise)
            self.message = green(ui.reset_message(self.exercise))
        except actions.ResetError as error:
            self.message = red(error)
        self.run_exercise()

    def show_solution(self) -> None:
        if self.state.is_done(self.exercise):
            self.message = f"Solution: {cyan(self.exercise.solution)}"
        else:
            self.message = yellow(
                "Finish the exercise first. "
                f"(Stuck? `python3 -m pylings solution {self.exercise.name} --force`)"
            )

    def quit(self) -> None:
        self.running = False


def watch(session: Session) -> None:
    if session.current is None:
        print(ui.ALL_DONE)
        return
    try:
        Watcher(session, session.current, keyboard.from_stdin()).loop()
    except KeyboardInterrupt:
        print()
        return
    if session.current is None:
        print("\n" + ui.ALL_DONE)
