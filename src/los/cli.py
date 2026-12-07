"""The `los` command. Each module of `los.commands` adds its own subcommand with `register(subparsers)`."""

import argparse
import importlib
import pkgutil

from los import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the parser and let each module of `los.commands` register its subcommand."""
    from los import commands

    parser = argparse.ArgumentParser(prog="los", description="Regulation-driven loan origination, proof of concept.")
    parser.add_argument("--version", action="version", version=f"los {__version__}")
    subparsers = parser.add_subparsers(dest="command", title="commands")
    for info in sorted(pkgutil.iter_modules(commands.__path__), key=lambda item: item.name):
        module = importlib.import_module(f"{commands.__name__}.{info.name}")
        register = getattr(module, "register", None)
        if register is not None:
            register(subparsers)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the command line. With no command, print the help and return 0."""
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0
    return int(handler(args) or 0)
