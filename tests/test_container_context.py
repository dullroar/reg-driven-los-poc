"""The demonstration image has each file that the product reads at run time. No test here starts Docker.

The list of files comes from the source: each path that `src/los` or `scripts/trace.py` builds from the repository
root. The test then reads `Dockerfile.demo` and `.dockerignore` as Docker reads them.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TRACE = ROOT / "scripts" / "trace.py"
# `scripts/trace.py` reads only the Python files of these folders (the function `markers`).
ONLY_PYTHON = ("tests", "src")


def _anchor(node: ast.AST, source: Path) -> Path | None:
    """The folder of `Path(__file__).resolve()` with `.parent` or `.parents[n]`, else `None`."""
    if isinstance(node, ast.Attribute) and node.attr == "parent":
        base = _anchor(node.value, source)
        return base.parent if base else None
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == "parents":
        base = _anchor(node.value.value, source)
        return base.parents[node.slice.value] if base else None
    return source if ast.unparse(node) in ("Path(__file__).resolve()", "Path(__file__)") else None


def _path(node: ast.AST, source: Path, names: dict[str, Path]) -> Path | None:
    """The value of a path expression: an anchor, a known name, or one of these with `/ "text"`."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        left = _path(node.left, source, names)
        right = node.right
        if left is None:
            return None
        return left / right.value if isinstance(right, ast.Constant) else left
    if isinstance(node, ast.Name):
        return names.get(node.id)
    return _anchor(node, source)


def _paths_of(source: Path) -> set[Path]:
    tree = ast.parse(source.read_text(encoding="utf-8"))
    # `root` is the parameter of `Trace`. Its default is `ROOT`.
    names: dict[str, Path] = {"root": ROOT}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            value = _path(node.value, source, names)
            if value is not None:
                names[node.targets[0].id] = value
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp | ast.Attribute | ast.Subscript):
            value = _path(node, source, names)
            if value is not None:
                found.add(value)
    return found


def run_time_paths() -> list[str]:
    """Each file or folder outside `src/` that the product reads, relative to the repository root."""
    found = set()
    for source in [*sorted((ROOT / "src" / "los").rglob("*.py")), TRACE]:
        found |= _paths_of(source)
    relative = {path.relative_to(ROOT) for path in found if path != ROOT and path.is_relative_to(ROOT)}
    # A folder that only holds other folders of the list (`docs`, `data`) is not a read by itself.
    leaves = {path for path in relative if not any(other != path and other.is_relative_to(path) for other in relative)}
    return sorted(path.as_posix() for path in leaves if path.parts[0] != "src" and (ROOT / path).exists())


def _regex(pattern: str) -> re.Pattern:
    parts = re.split(r"(\*\*/|\*\*|\*)", pattern.strip("/"))
    words = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*"}
    return re.compile("".join(words.get(part, re.escape(part)) for part in parts))


def ignored(path: str) -> bool:
    """True when `.dockerignore` removes the path. The last line that matches decides."""
    parts = path.split("/")
    prefixes = ["/".join(parts[: n + 1]) for n in range(len(parts))]
    answer = False
    for line in (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        pattern = _regex(line.removeprefix("!"))
        if any(pattern.fullmatch(prefix) for prefix in prefixes):
            answer = not line.startswith("!")
    return answer


def copied(path: str) -> bool:
    """True when a `COPY` line of `Dockerfile.demo` puts the file at the same place below `/app`."""
    for line in (ROOT / "Dockerfile.demo").read_text(encoding="utf-8").splitlines():
        words = line.split()
        if not words or words[0] != "COPY" or words[1].startswith("--"):
            continue
        *sources, target = words[1:]
        for source in sources:
            name = source.strip("/")
            if (path == name or path.startswith(f"{name}/")) and target.strip("./") in (name, ""):
                return True
    return False


def files_below(path: str) -> list[str]:
    """The files that the product reads at this place."""
    full = ROOT / path
    if full.is_file():
        return [path]
    pattern = "*.py" if path.split("/")[0] in ONLY_PYTHON else "*"
    return sorted(
        item.relative_to(ROOT).as_posix()
        for item in full.rglob(pattern)
        if item.is_file() and "__pycache__" not in item.parts and not item.name.startswith(".")
    )


def test_the_list_from_the_code_holds_the_known_reads():
    found = run_time_paths()
    for name in (
        "scripts/trace.py",
        "tests",
        "data/reference",
        "docs/spec/regulation-driven-loan-origination-requirements.md",
        "docs/spec/deferred.csv",
        "docs/institution/decisions.csv",
    ):
        assert name in found


@pytest.mark.parametrize("path", [*run_time_paths(), "docs/spec", "docs/institution", "docs/job-aids", "data"])
def test_image_has_each_file_that_the_product_reads(path):
    files = files_below(path)
    assert files, path
    missing = [name for name in files if ignored(name) or not copied(name)]
    assert not missing, f"{len(missing)} file(s) are not in the image, for example {missing[0]}"


@pytest.mark.parametrize(
    "path",
    ["scripts/dev.py", "scripts/AGENTS.md", "plans/AGENTS.md", "test-cases/run.py", "tools/capture_screens.py"],
)
def test_image_does_not_get_what_the_product_does_not_read(path):
    assert ignored(path) or not copied(path)


def test_image_gets_only_the_python_text_of_the_tests():
    others = [
        item.relative_to(ROOT).as_posix()
        for item in (ROOT / "tests").rglob("*")
        if item.is_file() and item.suffix != ".py"
    ]
    assert others
    assert all(ignored(name) for name in others)
