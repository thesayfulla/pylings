import re
from dataclasses import dataclass
from enum import StrEnum

DETAIL_LINES = 25

_RAN = re.compile(r"^Ran (\d+) tests? in ", re.M)
_OK = re.compile(r"^OK\b", re.M)
_FAILED = re.compile(r"^FAILED \(([^)]*)\)\s*$", re.M)
_FAILED_COUNT = re.compile(r"(\w[\w ]*)=(\d+)")
_BLOCK_SEPARATOR = "=" * 70 + "\n"
_BODY_SEPARATOR = "-" * 70 + "\n"


class Status(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    NOT_STARTED = "not_started"
    ERROR = "error"
    TIMEOUT = "timeout"


@dataclass(frozen=True)
class Result:
    status: Status
    ran: int = 0
    failures: int = 0
    errors: int = 0
    output: str = ""
    detail: str = ""

    @property
    def passed(self) -> bool:
        return self.status == Status.PASS

    @property
    def broken(self) -> int:
        return self.failures + self.errors


@dataclass(frozen=True)
class FailureBlock:
    kind: str
    header: str
    traceback: str

    @property
    def is_not_implemented(self) -> bool:
        exception = self.traceback.rstrip().rpartition("\n")[-1]
        return self.kind == "ERROR" and exception.startswith("NotImplementedError")

    @property
    def detail(self) -> str:
        return self.header + "\n" + tail(self.traceback, DETAIL_LINES - 1)


def parse(output: str, returncode: int) -> Result:
    ran_match = _RAN.search(output)
    if ran_match is None:
        return Result(Status.ERROR, output=output, detail=tail(output))

    ran = int(ran_match.group(1))
    if ran == 0:
        return Result(Status.ERROR, output=output, detail="No tests ran.\n" + tail(output))
    if returncode == 0 and _OK.search(output):
        return Result(Status.PASS, ran, output=output)

    failures, errors = _parse_counts(output)
    blocks = _parse_blocks(output)
    if blocks and all(block.is_not_implemented for block in blocks):
        return Result(Status.NOT_STARTED, ran, failures, errors, output)
    return Result(Status.FAIL, ran, failures, errors, output, _most_useful_detail(blocks, output))


def tail(text: str, limit: int = DETAIL_LINES) -> str:
    lines = text.rstrip().splitlines()
    if len(lines) > limit:
        lines = ["  ...", *lines[-(limit - 1):]]
    return "\n".join(lines)


def _parse_counts(output: str) -> tuple[int, int]:
    failed = _FAILED.search(output)
    counts = dict(_FAILED_COUNT.findall(failed.group(1))) if failed else {}
    return int(counts.get("failures", 0)), int(counts.get("errors", 0))


def _parse_blocks(output: str) -> list[FailureBlock]:
    report, summary_separator, _ = output.rpartition("\n" + _BODY_SEPARATOR + "Ran ")
    if not summary_separator:
        report = output

    blocks = []
    for chunk in report.split(_BLOCK_SEPARATOR)[1:]:
        header, _, rest = chunk.partition("\n")
        kind = header.partition(":")[0]
        if kind in ("FAIL", "ERROR"):
            traceback = rest.split(_BODY_SEPARATOR, 1)[-1]
            blocks.append(FailureBlock(kind, header.strip(), traceback.rstrip()))
    return blocks


def _most_useful_detail(blocks: list[FailureBlock], output: str) -> str:
    if not blocks:
        return tail(output)
    first_real_failure = next((block for block in blocks if not block.is_not_implemented), blocks[0])
    return first_real_failure.detail
