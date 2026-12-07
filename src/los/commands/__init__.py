"""The subcommands of `los`, one module for each command.

`los.cli` imports each module of this package and calls its `register(subparsers)`.
A command module adds its parser with `subparsers.add_parser(...)` and sets the function
to run with `parser.set_defaults(handler=...)`. The handler takes the parsed arguments and
returns the exit code. No step edits `cli.py` to add a command.
"""
