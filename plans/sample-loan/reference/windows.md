# How to run this plan on Windows

The product and its tools assume Linux. Two settings make them run in a Windows checkout. They change no tracked file.

## Line endings

The release files in `suite_data/` and `suite.lock.json` are checked byte for byte. If Git converts their line endings, each `los` command fails with `noncanonical JSON`.

Set this in the worktree of the plan, before the first checkout of files:

```bash
git config extensions.worktreeConfig true
git config --worktree core.autocrlf false
```

If the files are there already and the worktree is clean, delete the tracked files and get them again with `git checkout -- .`.

## Time zones

The Python of Windows has no time zone database. Each `los` command then fails with `No time zone found with key America/Chicago`. The locked dependencies do not hold the package `tzdata`, and a step must not change the lock file.

Install the package `tzdata` in a folder outside the repository. Set the variable `PYTHONTZPATH` to the folder `tzdata/zoneinfo` of that package before each command.

```bash
uv pip install --target <folder outside the repository> tzdata
export PYTHONTZPATH=<that folder>/tzdata/zoneinfo
```

## Time of the main commands

- `python3 scripts/dev.py los demo --db var/x.sqlite3 --reset --prepare-only`: 45 seconds.
