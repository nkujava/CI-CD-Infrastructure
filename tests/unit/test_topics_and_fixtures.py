"""Unit checks for topic naming and for the shared test scene files.

Integration tests listen on topics computed by these rules, so a change here
would otherwise show up only as a confusing "no messages received" failure.
Needs: `wauto_sim_config` importable (see tests/README.md). No ROS or Chrono.
Pass: topic names resolve as documented and every fixture scene validates.
"""

from pathlib import Path

import pytest

wsc = pytest.importorskip("wauto_sim_config", reason="wauto_sim_config is not on PYTHONPATH")

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
SCENES = sorted(FIXTURES.glob("*.yaml"))


def test_private_topics_resolve_under_the_chros_node():
    assert wsc.CHROS_NODE_NAME == "chrono_ros_node"
    assert (wsc.resolve_runner_topic("~/wautosim/ground_truth/odom")
            == "/chrono_ros_node/wautosim/ground_truth/odom")
    assert (wsc.resolve_runner_topic("~/output/cam/image")
            == "/chrono_ros_node/output/cam/image")


def test_absolute_topics_are_unchanged():
    assert wsc.resolve_runner_topic("/clock") == "/clock"
    assert wsc.resolve_runner_topic("/a/b") == "/a/b"


def test_sensor_message_types_are_fixed_per_sensor():
    assert wsc.SENSOR_ROS_MSG_TYPES == {
        "camera": "sensor_msgs/msg/Image",
        "lidar": "sensor_msgs/msg/PointCloud2",
        "gps": "sensor_msgs/msg/NavSatFix",
        "imu": "sensor_msgs/msg/Imu",
        "tachometer": None,
    }


def test_ground_truth_defaults_match_integration_tests():
    gt = wsc.InternalGroundTruth()
    assert gt.topic == "~/wautosim/ground_truth/odom"
    assert (gt.frame_id, gt.child_frame_id) == ("map", "base_link")
    assert wsc.DriverInputMap().native_topic == "~/input/driver_inputs"


def test_fixture_scenes_exist():
    assert SCENES, f"No scene files found in {FIXTURES}"


@pytest.mark.parametrize("scene", SCENES, ids=lambda p: p.name)
def test_fixture_scene_is_valid(scene):
    cfg = wsc.load(scene)
    # Tests must not open graphics windows or wait for unknown inputs.
    assert cfg.simulation.render is False, f"{scene.name} must run headless"
    assert cfg.extensions.handlers == [], f"{scene.name} should not load plugins"
