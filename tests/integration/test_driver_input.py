"""Check that a ROS driver command reaches the simulated vehicle.

Scene: fixtures/minimal_scene.yaml (native driver input: Chrono's own
chrono_ros_interfaces/msg/DriverInputs handler on ~/input/driver_inputs).
Needs: the WAutoSim Docker container with chrono_ros_interfaces sourced.
Pass: with throttle applied, the ground-truth odometry shows the vehicle moving
more than 3 m from where it was parked within 45 s. A parked car does not move
that far, so this separates "input received" from settling or noise.
"""

import math

import pytest

ODOM = "~/wautosim/ground_truth/odom"
MIN_DISTANCE_M = 3.0


@pytest.fixture(scope="module")
def sim(launch_simulator):
    return launch_simulator("minimal_scene.yaml")


def _position(msg):
    p = msg.pose.pose.position
    return p.x, p.y


def test_throttle_moves_the_vehicle(sim, ros, resolve_topic):
    from chrono_ros_interfaces.msg import DriverInputs

    odom = resolve_topic(ODOM)
    start = _position(ros.collect(odom, "nav_msgs/msg/Odometry", context=sim)[-1])

    command = DriverInputs()
    command.throttle = 0.5
    command.steering = 0.0
    command.braking = 0.0

    def moved_far_enough(msgs):
        return bool(msgs) and math.dist(start, _position(msgs[-1])) > MIN_DISTANCE_M

    received = ros.publish_until(
        resolve_topic("~/input/driver_inputs"), command,
        listen_topic=odom, listen_type="nav_msgs/msg/Odometry",
        until=moved_far_enough, timeout=45.0, period=0.05)
    assert received, f"No odometry while driving.\n{sim.output()}"
    distance = math.dist(start, _position(received[-1]))
    assert distance > MIN_DISTANCE_M, (
        f"Vehicle moved only {distance:.2f} m with throttle 0.5.\n{sim.output()}")
