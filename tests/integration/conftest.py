"""Shared setup for integration tests: start WAutoSim and listen to its ROS topics.

Two fixtures are provided:

* ``launch_simulator``: a factory that starts the real runner on a fixture
  config, waits until simulation time advances, and stops it after the test
  module finishes (even when a test fails).
* ``ros``: a small rclpy helper for waiting on messages and publishing commands.

Everything here needs the WAutoSim Docker container (Chrono + ROS). Outside it,
every integration test is skipped.
"""

from __future__ import annotations

import importlib
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

import pytest

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _in_docker() -> bool:
    return sys.platform == "linux" and Path("/.dockerenv").exists()


def pytest_collection_modifyitems(config, items):
    if _in_docker():
        return
    skip = pytest.mark.skip(reason="Run integration tests inside the WAutoSim Docker container.")
    here = Path(__file__).parent
    for item in items:
        if here in Path(item.path).parents:
            item.add_marker(skip)


def import_msg(type_str: str):
    """Import a ROS message class from 'pkg/msg/Type'."""
    pkg, sub, name = type_str.split("/")
    return getattr(importlib.import_module(f"{pkg}.{sub}"), name)


# --------------------------------------------------------------------------- #
#  Background processes (runner, mock perception node)
# --------------------------------------------------------------------------- #
class BackgroundProcess:
    """A subprocess in its own process group, with output captured to a log file."""

    def __init__(self, argv: list[str], log_path: Path):
        self.log_path = log_path
        self._log = log_path.open("w")
        # A private process group lets cleanup reach child processes too
        # (the runner starts a separate chrono_ros_node process).
        self.process = subprocess.Popen(
            argv, stdout=self._log, stderr=subprocess.STDOUT, start_new_session=True)

    def output(self) -> str:
        return self.log_path.read_text(errors="replace")

    def is_running(self) -> bool:
        return self.process.poll() is None

    def stop(self) -> None:
        if self.is_running():
            self.process.send_signal(signal.SIGINT)
            try:
                self.process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                pass
        try:
            os.killpg(self.process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.process.wait(timeout=5)
        self._log.close()


class Simulator(BackgroundProcess):
    """The WAutoSim runner started on one fixture config."""

    def __init__(self, config: Path, log_path: Path):
        self.config = config
        super().__init__([sys.executable, "-u", "-m", "wauto_sim_chrono_runner",
                          "--config", str(config)], log_path)

    def sim_time(self) -> float:
        times = re.findall(r"\[runner\] t=(\d+(?:\.\d+)?)s", self.output())
        return max((float(t) for t in times), default=0.0)

    def wait_for_progress(self, min_sim_time: float = 1.0, timeout: float = 90.0) -> None:
        deadline = time.monotonic() + timeout
        while self.sim_time() < min_sim_time:
            if not self.is_running():
                pytest.fail(f"Simulator exited before progress:\n{self.output()}")
            if time.monotonic() > deadline:
                pytest.fail(f"No simulation progress within {timeout:.0f} s:\n{self.output()}")
            time.sleep(0.1)


@pytest.fixture(scope="module")
def launch_simulator(tmp_path_factory):
    """Factory: ``sim = launch_simulator("scene.yaml")`` starts WAutoSim on a fixture
    config and returns once simulation time reaches 1 s. Stopped at module end."""
    started: list[BackgroundProcess] = []

    def _launch(config_name: str) -> Simulator:
        log_dir = tmp_path_factory.mktemp("sim")
        sim = Simulator(FIXTURES / config_name, log_dir / "simulation.log")
        started.append(sim)
        sim.wait_for_progress()
        return sim

    yield _launch
    for process in reversed(started):
        process.stop()


@pytest.fixture(scope="module")
def launch_process(tmp_path_factory):
    """Factory for extra background processes (for example a ROS node)."""
    started: list[BackgroundProcess] = []

    def _launch(argv: list[str], name: str) -> BackgroundProcess:
        log_dir = tmp_path_factory.mktemp(name)
        process = BackgroundProcess(argv, log_dir / f"{name}.log")
        started.append(process)
        return process

    yield _launch
    for process in reversed(started):
        process.stop()


# --------------------------------------------------------------------------- #
#  ROS helper
# --------------------------------------------------------------------------- #
class RosProbe:
    """Wait for messages on topics and publish test commands from one rclpy node."""

    def __init__(self, node):
        from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
        self.node = node
        # Best-effort subscribers accept both reliable and best-effort publishers
        # (sensor topics are often best-effort), so no message is missed by QoS.
        self.sub_qos = QoSProfile(depth=50, reliability=ReliabilityPolicy.BEST_EFFORT,
                                  durability=DurabilityPolicy.VOLATILE)
        # Reliable publishers reach both reliable and best-effort subscribers.
        self.pub_qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE,
                                  durability=DurabilityPolicy.VOLATILE)

    def spin(self, seconds: float) -> None:
        import rclpy
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            rclpy.spin_once(self.node, timeout_sec=min(0.05, max(0.0, end - time.monotonic())))

    def collect(self, topic: str, msg_type: str, *, count: int = 1, timeout: float = 20.0,
                until=None, context=None) -> list:
        """Return the first ``count`` messages received on ``topic``.

        ``until(msg)`` optionally keeps collecting until a message satisfies it.
        ``context`` is a process whose log is attached to failure messages.
        """
        received: list = []
        sub = self.node.create_subscription(import_msg(msg_type), topic, received.append,
                                            self.sub_qos)
        try:
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                self.spin(0.05)
                done = len(received) >= count
                if until is not None:
                    done = done and any(until(m) for m in received)
                if done:
                    return received
        finally:
            self.node.destroy_subscription(sub)
        detail = f"\n--- {type(context).__name__} log ---\n{context.output()}" if context else ""
        pytest.fail(f"Received {len(received)} message(s) on '{topic}' ({msg_type}) within "
                    f"{timeout:.0f} s; expected {count}"
                    f"{' matching the condition' if until else ''}.{detail}")

    def count_for(self, topic: str, msg_type: str, seconds: float) -> int:
        """Count messages received on ``topic`` over a fixed listening window."""
        received: list = []
        sub = self.node.create_subscription(import_msg(msg_type), topic, received.append,
                                            self.sub_qos)
        try:
            self.spin(seconds)
        finally:
            self.node.destroy_subscription(sub)
        return len(received)

    def publish_until(self, topic: str, message, *, listen_topic: str, listen_type: str,
                      until, timeout: float = 20.0, period: float = 0.1) -> list:
        """Publish ``message`` repeatedly while listening on ``listen_topic``.

        Stops as soon as ``until(received_messages)`` is true or ``timeout`` passes,
        and returns the received messages (the caller asserts on them). Repeating
        the message means a slow DDS discovery cannot make a single send get lost.
        """
        received: list = []
        pub = self.node.create_publisher(type(message), topic, self.pub_qos)
        sub = self.node.create_subscription(import_msg(listen_type), listen_topic,
                                            received.append, self.sub_qos)
        try:
            end = time.monotonic() + timeout
            while time.monotonic() < end and not until(received):
                pub.publish(message)
                self.spin(period)
        finally:
            self.node.destroy_subscription(sub)
            self.node.destroy_publisher(pub)
        return received


@pytest.fixture(scope="session")
def ros():
    """One rclpy node shared by all integration tests in this session."""
    rclpy = pytest.importorskip("rclpy", reason="rclpy is required for ROS integration tests.")
    rclpy.init()
    node = rclpy.create_node("wautosim_integration_tests")
    try:
        yield RosProbe(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


@pytest.fixture(scope="session")
def resolve_topic():
    """Function giving a runner topic's absolute name ('~/x' lives under the chros node)."""
    from wauto_sim_config import resolve_runner_topic
    return resolve_runner_topic
