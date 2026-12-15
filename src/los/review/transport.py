"""Bounded one-shot transport to the operator-selected local review process.

This module does not interpret the payload or response. The caller owns schema,
identity, authorization and freshness validation.
"""

from __future__ import annotations

import math
import os
import selectors
import signal
import subprocess
import time
from contextlib import suppress
from pathlib import Path

MAX_MESSAGE_BYTES = 256 * 1024
MAX_STDERR_BYTES = 64 * 1024
TIMEOUT_SECONDS = 10.0


class TransportError(Exception):
    """A scoped failure code without child output, paths or request data."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def exchange(
    request: bytes,
    *,
    timeout_seconds: float = TIMEOUT_SECONDS,
    max_request_bytes: int = MAX_MESSAGE_BYTES,
    max_stdout_bytes: int = MAX_MESSAGE_BYTES,
    max_stderr_bytes: int = MAX_STDERR_BYTES,
    march_fixture: bool = False,
) -> bytes:
    """Send one bounded byte request to the configured fixed module and return stdout bytes.

    The options are code-level limits for the caller, never loan or HTTP inputs.
    No child output is included in a failure. A successful exit does not validate
    the returned message.
    """
    if not isinstance(request, bytes):
        raise TransportError("invalid_request")
    limits = (max_request_bytes, max_stdout_bytes, max_stderr_bytes)
    if any(type(n) is not int or n < 0 for n in limits) or any(
        n > cap for n, cap in zip(limits, (MAX_MESSAGE_BYTES, MAX_MESSAGE_BYTES, MAX_STDERR_BYTES), strict=True)
    ):
        raise TransportError("invalid_limits")
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)):
        raise TransportError("invalid_limits")
    if timeout_seconds <= 0 or timeout_seconds > TIMEOUT_SECONDS or not math.isfinite(timeout_seconds):
        raise TransportError("invalid_limits")
    if len(request) > max_request_bytes:
        raise TransportError("request_too_large")

    python = os.environ.get("RDD_REVIEW_PYTHON", "")
    root = os.environ.get("RDD_REVIEW_ROOT", "")
    if not python or not root or not Path(python).is_absolute() or not Path(root).is_absolute():
        raise TransportError("unavailable")
    if not Path(python).is_file() or not os.access(python, os.X_OK) or not Path(root).is_dir():
        raise TransportError("unavailable")

    # Do not inherit PATH, home directories, credentials, proxies, Python paths or telemetry settings.
    env = {"PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1", "PYTHONUTF8": "1"}
    command = [python, "-m", "orchestrator.los_review"]
    if march_fixture:
        command.append("--march-fixture")
    deadline = time.monotonic() + timeout_seconds
    try:
        child = subprocess.Popen(
            command,
            cwd=root,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            close_fds=True,
            start_new_session=True,
            bufsize=0,
        )
    except (OSError, ValueError):
        raise TransportError("startup_failed") from None

    assert child.stdin is not None and child.stdout is not None and child.stderr is not None
    selector = None
    success = False
    try:
        selector = selectors.DefaultSelector()
        for pipe in (child.stdin, child.stdout, child.stderr):
            os.set_blocking(pipe.fileno(), False)
        selector.register(child.stdout, selectors.EVENT_READ, "stdout")
        selector.register(child.stderr, selectors.EVENT_READ, "stderr")
        if request:
            selector.register(child.stdin, selectors.EVENT_WRITE, "stdin")
        else:
            child.stdin.close()
        output = bytearray()
        errors = bytearray()
        position = 0
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TransportError("timeout")
            for key, _ in selector.select(remaining):
                pipe, kind = key.fileobj, key.data
                if kind == "stdin":
                    try:
                        sent = os.write(pipe.fileno(), request[position : position + 65536])
                    except BlockingIOError:
                        continue
                    except BrokenPipeError:
                        raise TransportError("input_closed") from None
                    if sent <= 0:
                        raise TransportError("input_closed")
                    position += sent
                    if position == len(request):
                        selector.unregister(pipe)
                        pipe.close()
                else:
                    try:
                        data = os.read(pipe.fileno(), 65536)
                    except BlockingIOError:
                        continue
                    if not data:
                        selector.unregister(pipe)
                        pipe.close()
                        continue
                    target, limit = (output, max_stdout_bytes) if kind == "stdout" else (errors, max_stderr_bytes)
                    if len(target) + len(data) > limit:
                        raise TransportError(f"{kind}_too_large")
                    target.extend(data)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TransportError("timeout")
        try:
            code = child.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            raise TransportError("timeout") from None
        if code:
            raise TransportError("child_failed")
        success = True
        return bytes(output)
    except TransportError:
        raise
    except (OSError, ValueError):
        raise TransportError("transport_failed") from None
    finally:
        if selector is not None:
            selector.close()
        if not success:
            # A child can have descendants that keep the pipes open. Kill the whole
            # session even when the leader has already exited, then reap the leader.
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            except OSError:
                with suppress(ProcessLookupError):
                    child.kill()
        for pipe in (child.stdin, child.stdout, child.stderr):
            if not pipe.closed:
                pipe.close()
        if child.poll() is None:
            with suppress(ProcessLookupError):
                child.kill()
        child.wait()
