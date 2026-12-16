"""The files of the container of the demonstration, read as text. No test here starts Docker."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
IMAGE = "ghcr.io/dullroar/reg-driven-los-poc"
PORT = "127.0.0.1:8000:8000"
VOLUME = "los-demo-data"

START = ("Start LOS Demo.cmd", "Start LOS Demo.command", "start-los-demo.sh")
STOP = ("Stop LOS Demo.cmd", "Stop LOS Demo.command", "stop-los-demo.sh")
RESET = ("Reset LOS Demo.cmd", "Reset LOS Demo.command", "reset-los-demo.sh")
SHELL = tuple(name for name in START + STOP + RESET if not name.endswith(".cmd"))
WINDOWS = tuple(name for name in START + STOP + RESET if name.endswith(".cmd"))


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def code(path: str) -> str:
    """The text with no comment line, so that a comment cannot satisfy a test."""
    comment = ("rem ", "::") if path.endswith(".cmd") else ("#",)
    lines = read(path).splitlines()
    return "\n".join(line for line in lines if not line.strip().lower().startswith(comment))


def instructions(name: str) -> list[str]:
    """The lines of `Dockerfile.demo` with the instruction `name`. A line that continues is one line."""
    joined = code("Dockerfile.demo").replace("\\\n", " ")
    return [line for line in joined.splitlines() if line.split(" ", 1)[0] == name]


def test_image_has_a_small_python_base():
    assert instructions("FROM") == ["FROM python:3.12-slim"]


def test_image_runs_as_a_user_that_is_not_root():
    users = instructions("USER")
    assert users
    assert users[-1].split()[1] not in ("root", "0")


def test_image_installs_only_the_locked_product_dependencies():
    syncs = [line for line in instructions("RUN") if "uv sync" in line]
    assert syncs
    for line in syncs:
        assert line.count("uv sync") == line.count("--locked") == line.count("--no-default-groups")
        assert "--group" not in line
        # An editable install keeps `src/los` beside `data/`. The product finds its files from that place.
        assert "--no-editable" not in line


@pytest.mark.parametrize("folder", ["src", "data", "docs"])
def test_image_copies_the_folders_of_the_product(folder):
    assert f"COPY {folder}/ {folder}/" in instructions("COPY")


def test_image_copies_no_other_folder():
    copied = [part for line in instructions("COPY") if "--from" not in line for part in line.split()[1:-1]]
    assert sorted(part for part in copied if part.endswith("/")) == ["data/", "docs/", "src/", "suite_data/", "tests/"]
    assert "COPY suite_data/ suite_data/" in instructions("COPY")
    assert "COPY suite.lock.json ./" in instructions("COPY")
    assert "." not in copied


def test_image_sets_the_database_the_job_aids_the_volume_and_the_port():
    env = " ".join(instructions("ENV"))
    assert "LOS_DB=/data/los.sqlite3" in env
    assert "LOS_DOCS_DIR=/app/docs/job-aids" in env
    assert instructions("VOLUME") == ["VOLUME /data"]
    assert instructions("EXPOSE") == ["EXPOSE 8000"]
    assert any("chown" in line and "/data" in line for line in instructions("RUN"))


def test_image_health_check_reads_healthz_with_python():
    [check] = instructions("HEALTHCHECK")
    assert "python" in check
    assert "/healthz" in check
    assert "curl" not in check


def test_image_starts_the_demonstration_on_each_interface():
    assert instructions("CMD") == ['CMD ["los", "demo", "--host", "0.0.0.0", "--port", "8000"]']


def test_image_build_makes_no_session_key():
    # A key that the build makes is the same in each copy of the image.
    assert not any("los demo" in line for line in instructions("RUN"))


@pytest.mark.parametrize("name", [".git", ".venv", "var", "tests", "plans", "test-cases", "**/*.sqlite3", "**/*.key"])
def test_dockerignore_keeps_the_image_small_and_clean(name):
    assert name in read(".dockerignore").splitlines()


@pytest.mark.parametrize("name", ["src", "data", "docs", "README.md", "pyproject.toml", "uv.lock"])
def test_dockerignore_keeps_what_the_image_copies(name):
    assert name not in [line.strip().rstrip("/") for line in read(".dockerignore").splitlines()]


def test_launch_folder_holds_exactly_the_launchers():
    assert sorted(path.name for path in (ROOT / "launch").iterdir()) == sorted(START + STOP + RESET)


@pytest.mark.parametrize("name", START)
def test_start_launcher_limits_the_port_to_this_computer(name):
    text = code(f"launch/{name}")
    published = re.findall(r"(?:\s-p|--publish)[\s=]+\"?([^\s\"]+)", text)
    assert published == [PORT]
    assert "--network" not in text


@pytest.mark.parametrize("name", START)
def test_start_launcher_does_each_act(name):
    text = code(f"launch/{name}")
    assert f"{IMAGE}:latest" in text
    assert "LOS_DEMO_IMAGE" in text
    assert "docker info" in text
    assert "Start Docker Desktop" in text
    assert "docker pull" in text
    assert "--name los-demo" in text
    assert f"-v {VOLUME}:/data" in text
    assert "docker start los-demo" in text
    assert "http://localhost:8000/healthz" in text
    assert "120" in text
    assert "http://localhost:8000/start" in text
    assert "Stop LOS Demo" in text or "stop-los-demo.sh" in text


@pytest.mark.parametrize("name", STOP)
def test_stop_launcher_stops_the_container_and_keeps_the_data(name):
    text = code(f"launch/{name}")
    assert "docker stop los-demo" in text
    assert "docker rm" not in text
    assert "docker volume rm" not in text


@pytest.mark.parametrize("name", RESET)
def test_reset_launcher_asks_before_it_removes(name):
    text = code(f"launch/{name}")
    question = text.index("Delete all demonstration work and start again? (y/n)")
    assert question < text.index("docker rm") < text.index(f"docker volume rm {VOLUME}")


@pytest.mark.parametrize("name", WINDOWS)
def test_windows_launcher_has_no_label(name):
    # `cmd` can miss a label in a file with Unix line ends. A file with no label has no such fault.
    lines = [line.strip().lower() for line in read(f"launch/{name}").splitlines()]
    assert not any(line.startswith(":") and not line.startswith("::") for line in lines)
    assert not any(re.search(r"\bgoto\b", line) for line in lines)


@pytest.mark.parametrize("name", SHELL)
def test_shell_launcher_can_run(name):
    path = ROOT / "launch" / name
    assert path.read_bytes().startswith(b"#!/")
    assert b"\r" not in path.read_bytes()
    assert path.stat().st_mode & 0o111


@pytest.mark.parametrize("name", SHELL)
def test_shell_launcher_has_correct_syntax(name):
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("this computer has no bash")
    done = subprocess.run([bash, "-n", str(ROOT / "launch" / name)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_each_file_names_the_same_image():
    files = ["Dockerfile.demo", ".github/workflows/image.yml", "docs/run-with-docker.md"]
    files += [f"launch/{name}" for name in START]
    files += [f"launch/{name}" for name in STOP + RESET]
    # A line with `--from=` names the image of a build tool, not the image of the product.
    texts = {path: "\n".join(line for line in read(path).splitlines() if "--from=" not in line) for path in files}
    named = {path: set(re.findall(r"ghcr\.io/[a-z0-9._-]+/[a-z0-9._-]+", text)) for path, text in texts.items()}
    for path in files[: 3 + len(START)]:
        assert named[path] == {IMAGE}, path
    for path, names in named.items():
        assert names <= {IMAGE}, path


def workflow() -> str:
    return code(".github/workflows/image.yml")


def test_workflow_uses_no_action_but_the_pinned_checkout():
    pinned = re.findall(r"uses:\s*(actions/checkout@[0-9a-f]{40})", read(".github/workflows/test.yml"))
    assert pinned
    assert re.findall(r"uses:\s*(\S+)", workflow()) == [pinned[0]]


def test_workflow_starts_only_for_a_version_tag_or_a_person():
    triggers = workflow().split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    assert 'tags: ["v*"]' in triggers
    assert "workflow_dispatch:" in triggers
    assert "pull_request" not in triggers
    assert "branches" not in triggers


def test_workflow_permissions():
    block = workflow().split("\npermissions:\n", 1)[1].split("\njobs:", 1)[0]
    assert sorted(line.strip() for line in block.splitlines() if line.strip()) == [
        "contents: read",
        "packages: write",
    ]


def test_workflow_tests_the_image_before_it_pushes_it():
    text = workflow()
    order = ["docker build", "docker run", "/healthz", "/start", "docker push"]
    places = [text.index(word) for word in order]
    assert places == sorted(places)
    assert "-f Dockerfile.demo" in text
    assert ":latest" in text


def test_document_says_the_limits_of_the_demonstration():
    text = read("docs/run-with-docker.md")
    for part in ("fictional", "no password", "https://www.docker.com/products/docker-desktop/"):
        assert part in text
    for name in START + STOP + RESET:
        assert name in text
