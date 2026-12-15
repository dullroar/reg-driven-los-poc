"""The actual fixed module runs only with synthetic input in a temporary root."""

import json
import os
import sys
import time
from pathlib import Path

import pytest

from los.review.transport import MAX_MESSAGE_BYTES, TransportError, exchange

MODULE = """
import json, os, sys, time
from pathlib import Path
mode = sys.stdin.buffer.read().decode()
if mode == "exchange":
    sys.stdout.buffer.write(b"response")
elif mode == "environment":
    sys.stdout.write(json.dumps(dict(os.environ), sort_keys=True))
elif mode == "stdout":
    sys.stdout.buffer.write(b"O" * 100000)
elif mode == "stderr":
    sys.stderr.buffer.write(b"SECRET-INPUT" + b"E" * 100000)
elif mode == "crash":
    Path("attempts.txt").write_text(Path("attempts.txt").read_text() + "x" if Path("attempts.txt").exists() else "x")
    sys.stderr.write("SECRET-INPUT")
    sys.exit(2)
elif mode == "sleep":
    Path("pid.txt").write_text(str(os.getpid()))
    time.sleep(30)
elif mode == "pipe-pressure":
    sys.stderr.buffer.write(b"e" * 50000)
    sys.stderr.flush()
    sys.stdout.buffer.write(b"o" * 200000)
elif mode == "input-pressure":
    pass
"""


@pytest.fixture
def fixture_root(tmp_path, monkeypatch):
    module = tmp_path / "orchestrator"
    module.mkdir()
    (module / "__init__.py").write_text("")
    (module / "los_review.py").write_text(MODULE)
    monkeypatch.setenv("RDD_REVIEW_ROOT", str(tmp_path))
    monkeypatch.setenv("RDD_REVIEW_PYTHON", sys.executable)
    return tmp_path


def reason(request, **kwargs):
    with pytest.raises(TransportError) as error:
        exchange(request, **kwargs)
    return error.value.reason, str(error.value)


def test_fixed_module_exchange_no_loan_file(fixture_root):
    before = {str(p.relative_to(fixture_root)) for p in fixture_root.rglob("*")}
    assert exchange(b"exchange") == b"response"
    assert {str(p.relative_to(fixture_root)) for p in fixture_root.rglob("*")} == before


def test_environment_does_not_inherit_secrets(fixture_root, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-provider-secret")
    monkeypatch.setenv("HTTP_PROXY", "http://synthetic-proxy")
    monkeypatch.setenv("PYTHONPATH", "synthetic-path")
    environment = json.loads(exchange(b"environment"))
    assert "OPENAI_API_KEY" not in environment and "HTTP_PROXY" not in environment
    assert "PYTHONPATH" not in environment and "HOME" not in environment
    assert environment["PYTHONDONTWRITEBYTECODE"] == "1"


def test_missing_or_untrusted_relative_paths_fail_without_start(fixture_root, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_PYTHON", "python")
    assert reason(b"exchange")[0] == "unavailable"
    monkeypatch.setenv("RDD_REVIEW_PYTHON", "/does-not-exist/python")
    assert reason(b"exchange")[0] == "unavailable"
    monkeypatch.setenv("RDD_REVIEW_PYTHON", sys.executable)
    monkeypatch.setenv("RDD_REVIEW_ROOT", "relative")
    assert reason(b"exchange")[0] == "unavailable"


def test_startup_failure_is_scoped(fixture_root, monkeypatch):
    bad = fixture_root / "bad-executable"
    bad.write_text("not an executable format")
    bad.chmod(0o700)
    monkeypatch.setenv("RDD_REVIEW_PYTHON", str(bad))
    assert reason(b"exchange") == ("startup_failed", "startup_failed")


def test_nonzero_exit_is_not_retried_and_stderr_is_not_exposed(fixture_root):
    code, message = reason(b"crash")
    assert code == message == "child_failed"
    assert (fixture_root / "attempts.txt").read_text() == "x"
    assert "SECRET-INPUT" not in message


@pytest.mark.parametrize(
    ("mode", "limit", "failure"),
    [
        (b"stdout", {"max_stdout_bytes": 1024}, "stdout_too_large"),
        (b"stderr", {"max_stderr_bytes": 1024}, "stderr_too_large"),
    ],
)
def test_output_limit_is_bounded_and_does_not_echo(fixture_root, mode, limit, failure):
    assert reason(mode, **limit) == (failure, failure)


def test_pipe_pressure_drains_both_streams(fixture_root):
    assert exchange(b"pipe-pressure") == b"o" * 200000


def test_timeout_kills_and_reaps_process(fixture_root):
    assert reason(b"sleep", timeout_seconds=0.5)[0] == "timeout"
    pid = int((fixture_root / "pid.txt").read_text())
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


def test_request_and_limits_refuse_before_spawn(fixture_root):
    assert reason(b"x" * (MAX_MESSAGE_BYTES + 1))[0] == "request_too_large"
    assert reason(b"x", timeout_seconds=11)[0] == "invalid_limits"
    assert reason(b"x", max_stdout_bytes=MAX_MESSAGE_BYTES + 1)[0] == "invalid_limits"
    assert reason(b"x", max_stderr_bytes=-1)[0] == "invalid_limits"
    assert not (fixture_root / "pid.txt").exists()


def test_output_and_input_are_served_concurrently(fixture_root):
    module = fixture_root / "orchestrator/los_review.py"
    module.write_text("""
import sys
sys.stdout.buffer.write(b"o" * 120000)
sys.stdout.flush()
sys.stderr.buffer.write(b"e" * 50000)
sys.stderr.flush()
request = sys.stdin.buffer.read()
sys.stdout.buffer.write(str(len(request)).encode())
""")
    request = b"x" * 200000
    assert exchange(request) == b"o" * 120000 + b"200000"


def test_early_stdin_close_is_not_a_success(fixture_root):
    module = fixture_root / "orchestrator/los_review.py"
    module.write_text("import os\nos.close(0)\n")
    assert reason(b"x" * 200000)[0] == "input_closed"


def test_timeout_kills_child_that_keeps_a_pipe_open(fixture_root):
    module = fixture_root / "orchestrator/los_review.py"
    module.write_text("""
import subprocess, sys
from pathlib import Path
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
Path("descendant-pid.txt").write_text(str(child.pid))
""")
    assert reason(b"x", timeout_seconds=0.5)[0] == "timeout"
    pid = int((fixture_root / "descendant-pid.txt").read_text())
    deadline = time.monotonic() + 1
    state = "R"
    while state not in (None, "Z") and time.monotonic() < deadline:
        try:
            state = Path(f"/proc/{pid}/stat").read_text().split(") ")[1][0]
        except FileNotFoundError:
            state = None
        if state not in (None, "Z"):
            time.sleep(0.01)
    assert state in (None, "Z")


def test_missing_module_is_scoped_child_failure(fixture_root):
    (fixture_root / "orchestrator/los_review.py").unlink()
    assert reason(b"synthetic loan input") == ("child_failed", "child_failed")


def test_oversize_kills_and_reaps_writer(fixture_root):
    module = fixture_root / "orchestrator/los_review.py"
    module.write_text("""
import os, sys, time
from pathlib import Path
Path("pid.txt").write_text(str(os.getpid()))
sys.stdin.buffer.read()
sys.stdout.buffer.write(b"x" * 100000)
sys.stdout.flush()
time.sleep(30)
""")
    assert reason(b"x", max_stdout_bytes=1024)[0] == "stdout_too_large"
    pid = int((fixture_root / "pid.txt").read_text())
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


def test_setup_error_after_spawn_reaps_child(fixture_root, monkeypatch):
    from los.review import transport

    started = []
    real_popen = transport.subprocess.Popen

    def launch(*args, **kwargs):
        child = real_popen(*args, **kwargs)
        started.append(child)
        return child

    def fail_pipe(*args):
        raise OSError("synthetic private detail")

    monkeypatch.setattr(transport.subprocess, "Popen", launch)
    monkeypatch.setattr(transport.os, "set_blocking", fail_pipe)
    assert reason(b"synthetic loan input") == ("transport_failed", "transport_failed")
    assert len(started) == 1 and started[0].poll() is not None
