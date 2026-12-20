import os
import subprocess
import sys
from pathlib import Path

from . import report
from .catalog import Exercise
from .report import Result, Status

TIMEOUT_SECONDS = 60


def run(ex: Exercise, root: Path) -> Result:
    return run_file(root, ex.test)


def run_solution(ex: Exercise, root: Path) -> Result:
    if ex.is_warmup:
        return run_file(root, ex.solution)
    return run_file(root, ex.test, solutions=True)


def run_file(
    root: Path | str,
    test_file: str,
    *,
    solutions: bool = False,
    timeout: float = TIMEOUT_SECONDS,
) -> Result:
    try:
        process = subprocess.run(
            [sys.executable, test_file],
            cwd=root,
            env=_test_environment(solutions),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as expired:
        return _timeout_result(expired)
    return report.parse(process.stdout + process.stderr, process.returncode)


def _test_environment(solutions: bool) -> dict[str, str]:
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.pop("SOLUTIONS", None)
    if solutions:
        env["SOLUTIONS"] = "1"
    return env


def _timeout_result(expired: subprocess.TimeoutExpired) -> Result:
    output = _as_text(expired.stdout) + _as_text(expired.stderr)
    detail = f"The tests did not finish within {expired.timeout} s: an infinite loop or a deadlock?"
    if output.strip():
        detail += "\n" + report.tail(output)
    return Result(Status.TIMEOUT, output=output, detail=detail)


def _as_text(stream: bytes | str | None) -> str:
    if isinstance(stream, bytes):
        return stream.decode("utf-8", "replace")
    return stream or ""
