"""Check that mock object detection publishes the objects the ego vehicle should see.

Scene: fixtures/mock_perception_scene.yaml (one mock cone 20 m ahead, one mock
cone 20 m behind, one ordinary box that is not a mock object).
Needs: the WAutoSim Docker container, the `mock_perception_sim` package on the
Python path, and the detection message package (`wauto_perception_msgs`, built
from WAutoDrive). Skipped if that message package is not available.
Starts: the runner plus `mock_perception_sim_node` (with simulated time).
Pass: detections arrive on the test topic, and each one contains exactly the
cone ahead, in the vehicle frame (x forward, y left) at about (20, 0).
"""

import importlib.util
import sys

import pytest

DETECTION_TOPIC = "/wautosim_test/objectdetection"
DETECTION_MSG = "wauto_perception_msgs/msg/ObjectArray"


@pytest.fixture(scope="module")
def perception(launch_simulator, launch_process):
    if importlib.util.find_spec("wauto_perception_msgs") is None:
        pytest.skip("wauto_perception_msgs is not built in this container "
                    "(it comes from the WAutoDrive workspace).")
    if importlib.util.find_spec("mock_perception_sim") is None:
        pytest.fail("mock_perception_sim is not importable; check PYTHONPATH.")
    sim = launch_simulator("mock_perception_scene.yaml")
    node = launch_process(
        [sys.executable, "-u", "-m", "mock_perception_sim.mock_perception_sim_node",
         "--ros-args",
         "-p", f"config_file:={sim.config}",
         "-p", f"detection_topic:={DETECTION_TOPIC}",
         "-p", "use_sim_time:=true"],
        "mock_perception")
    return sim, node


def _has_detection(msg) -> bool:
    return len(msg.objects) > 0


def test_detections_are_published(perception, ros):
    _, node = perception
    msgs = ros.collect(DETECTION_TOPIC, DETECTION_MSG, count=5, timeout=40,
                       until=_has_detection, context=node)
    assert len(msgs) >= 5


def test_only_the_cone_ahead_is_detected(perception, ros):
    _, node = perception
    msgs = ros.collect(DETECTION_TOPIC, DETECTION_MSG, count=3, timeout=40,
                       until=_has_detection, context=node)
    msg = next(m for m in reversed(msgs) if _has_detection(m))
    classes = [d.obj_class for d in msg.objects]
    assert classes == [9], (
        f"Expected only the cone ahead (class 9); got classes {classes}. "
        "Class 7 is behind the vehicle and the box is not a mock object.")
    det = msg.objects[0]
    assert abs(det.x - 20.0) < 2.0, f"forward distance {det.x:.2f} m, expected ~20"
    assert abs(det.y) < 1.0, f"lateral offset {det.y:.2f} m, expected ~0"
