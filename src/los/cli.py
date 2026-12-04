"""The `los` command. The plan `los-poc` adds the subcommands (init-db, load, serve, report)."""

import argparse

from los import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="los", description="Regulation-driven loan origination, proof of concept.")
    parser.add_argument("--version", action="version", version=f"los {__version__}")
    parser.parse_args(argv)
    parser.print_help()
    return 0
