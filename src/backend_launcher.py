"""Start the backend as a separate process when the desktop app needs it, and stop it on exit."""

import atexit
import subprocess
import sys
import time
from pathlib import Path

from src.api_client import is_backend_up

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STARTUP_TIMEOUT_SECONDS = 15
CHECK_INTERVAL_SECONDS = 0.2


def ensure_backend():
    """Start the backend if it isn't running and wait until it answers.

    Returns the process if this function started it, or None if it was already running
    (e.g. started by hand with --reload), so we never stop a backend we didn't start.
    """
    if is_backend_up():
        return None

    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=PROJECT_ROOT,
    )

    deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:  # if already exited: bad import, port in use...
            raise RuntimeError(f"Backend exited with code {process.returncode}")
        if is_backend_up():
            atexit.register(stop_backend, process)  # Stop it when the app exits, however it exits
            return process
        time.sleep(CHECK_INTERVAL_SECONDS)

    stop_backend(process)
    raise RuntimeError("Backend did not start in time")


def stop_backend(process):
    """Stop a backend started by ensure_backend (does nothing for None)."""
    if process is None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()  # Forced stop if it doesn't close its own
