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

## The index tool

On Windows, `python3 scripts/build_indexes.py` writes `plans/AGENTS.md` and `memory/AGENTS.md` with the line endings of Windows.
After each run, give the two files their line endings again before a commit: `sed -i 's/\r$//' plans/AGENTS.md memory/AGENTS.md`.
`git ls-files --eol` shows the line endings of a file in the index and in the worktree.

## Use Linux for the gates and the images

Run the gates and the walks on Linux, for example in WSL with a clone of the branch. On Windows, some tests fail for these causes only: file mode bits, the path separator and the right to make a link to a file. The images of the walks come from Linux.
