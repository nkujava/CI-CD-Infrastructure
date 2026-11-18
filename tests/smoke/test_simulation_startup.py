"""Launch real WAutoSim in Docker, observe progress, and request clean shutdown."""

import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

import pytest


def test_simulation_starts_and_stops(tmp_path):
    if sys.platform != "linux" or not Path("/.dockerenv").exists():
        pytest.skip("Run this test inside the WAutoSim Docker container.")

    config = Path(__file__).resolve().parents[1] / "fixtures/minimal_scene.yaml"
    log_path = tmp_path / "simulation.log"
    # A private process group lets cleanup reach the Chrono ROS subprocess too.
    with log_path.open("w") as log:
        process = subprocess.Popen(
            [sys.executable, "-u", "-m", "wauto_sim_chrono_runner",
             "--config", str(config)],
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            deadline = time.monotonic() + 60
            while True:
                output = log_path.read_text(errors="replace")
                times = re.findall(r"\[runner\] t=(\d+(?:\.\d+)?)s", output)
                if any(float(value) >= 1.0 for value in times):
                    break
                assert process.poll() is None, f"Simulator exited before progress:\n{output}"
                assert time.monotonic() < deadline, f"No progress within 60 seconds:\n{output}"
                time.sleep(0.1)

            # Signal the runner first so it can perform its own normal cleanup.
            process.send_signal(signal.SIGINT)
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                pytest.fail("Simulator did not stop within 15 seconds.\n" +
                            log_path.read_text(errors="replace"))
            output = log_path.read_text(errors="replace")
            assert process.returncode == 0, output
            assert "[runner] ended." in output, output
        finally:
            # Also remove surviving child processes on success, failure, or timeout.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=5)
