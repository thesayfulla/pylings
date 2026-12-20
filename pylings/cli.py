import sys
from argparse import ArgumentParser, RawDescriptionHelpFormatter

from .catalog import CatalogError
from .commands import COMMANDS, DEFAULT_COMMAND, PROGRAM, USAGE_ERROR
from .session import Session
from .terminal import red

DESCRIPTION = """\
A rustlings-style trainer: work through the exercises from easy to hard.
With no command, starts watch mode: it re-runs the current exercise
every time you save the file."""


def build_parser() -> ArgumentParser:
    parser = ArgumentParser(
        prog=PROGRAM,
        description=DESCRIPTION,
        formatter_class=RawDescriptionHelpFormatter,
    )
    parser.set_defaults(handler=DEFAULT_COMMAND)
    subparsers = parser.add_subparsers(dest="command")
    for command in COMMANDS:
        subparser = subparsers.add_parser(command.name, help=command.help)
        subparser.set_defaults(handler=command)
        command.add_arguments(subparser)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler.execute(args, Session.open())
    except (CatalogError, LookupError) as error:
        print(red(f"error: {error}"), file=sys.stderr)
        return USAGE_ERROR
