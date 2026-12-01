"""Check that ground truth waits for the start signal, then publishes.

Scene: fixtures/start_gating_scene.yaml (start signal is a std_msgs/msg/Bool on
/wautosim_test/start_signal, so no stack-specific message package is needed).
Needs: the WAutoSim Docker container.
Pass: the clock runs before the signal; no odometry arrives during a 3 s window
before the signal; odometry arrives within 20 s after publishing True.
"""

import pytest

ODOM = "~/wautosim/ground_truth/odom"


@pytest.fixture(scope="module")
def sim(launch_simulator):
    return launch_simulator("start_gating_scene.yaml")


def test_clock_runs_before_start_signal(sim, ros):
    ros.collect("/clock", "rosgraph_msgs/msg/Clock", count=5, context=sim)


def test_ground_truth_waits_for_then_follows_start_signal(sim, ros, resolve_topic):
    from std_msgs.msg import Bool

    topic = resolve_topic(ODOM)
    held = ros.count_for(topic, "nav_msgs/msg/Odometry", seconds=3.0)
    assert held == 0, f"{held} odometry message(s) published before the start signal"

    received = ros.publish_until(
        "/wautosim_test/start_signal", Bool(data=True),
        listen_topic=topic, listen_type="nav_msgs/msg/Odometry",
        until=lambda msgs: len(msgs) > 0)
    assert received, f"No odometry within 20 s after the start signal.\n{sim.output()}"
