"""Check that WAutoSim publishes its non-GPU ROS topics with sensible contents.

Scene: fixtures/ros_core_scene.yaml (one parked Audi facing north, a GPS and an
IMU, the always-on ground-truth odometry, and a custom ground-truth topic).
Needs: the WAutoSim Docker container (Chrono + ROS). One simulator is shared by
all tests in this file and stopped afterwards.
Pass: each topic delivers messages within 20 s and their values are plausible.
"""

import math

import pytest

SPAWN_LAT = 43.285134
SPAWN_LON = -89.10192

ODOM = "~/wautosim/ground_truth/odom"


def is_finite(*values):
    return all(math.isfinite(float(v)) for v in values)


@pytest.fixture(scope="module")
def sim(launch_simulator):
    return launch_simulator("ros_core_scene.yaml")


def test_clock_is_published_and_advances(sim, ros):
    msgs = ros.collect("/clock", "rosgraph_msgs/msg/Clock", count=20, context=sim)
    stamps = [m.clock.sec + m.clock.nanosec * 1e-9 for m in msgs]
    assert stamps[-1] > stamps[0], f"/clock did not advance: {stamps[0]} -> {stamps[-1]}"
    assert stamps[-1] > 0.0


def test_ground_truth_odometry_is_published(sim, ros, resolve_topic):
    topic = resolve_topic(ODOM)
    msg = ros.collect(topic, "nav_msgs/msg/Odometry", context=sim)[-1]
    assert msg.header.frame_id == "map"
    assert msg.child_frame_id == "base_link"
    p = msg.pose.pose.position
    q = msg.pose.pose.orientation
    assert is_finite(p.x, p.y, p.z, q.x, q.y, q.z, q.w)
    assert math.isclose(math.sqrt(q.x**2 + q.y**2 + q.z**2 + q.w**2), 1.0, abs_tol=1e-3)
    # Parked at the spawn point, which is the origin of the local frame.
    assert math.hypot(p.x, p.y) < 2.0, f"Parked vehicle reported at ({p.x:.2f}, {p.y:.2f})"


def test_ground_truth_heading_matches_spawn_heading(sim, ros, resolve_topic):
    """heading_deg 0 is compass north, which is yaw +90 deg in east/north/up axes."""
    from wauto_sim_config import read_odometry_ego
    msg = ros.collect(resolve_topic(ODOM), "nav_msgs/msg/Odometry", context=sim)[-1]
    yaw = read_odometry_ego(msg)["yaw"]
    error = math.remainder(yaw - math.pi / 2, 2 * math.pi)
    assert abs(error) < math.radians(5), f"yaw={math.degrees(yaw):.1f} deg, expected 90"


def test_ground_truth_publishes_continuously(sim, ros, resolve_topic):
    # Configured at 50 Hz of simulation time; allow a slower-than-real-time sim.
    count = ros.count_for(resolve_topic(ODOM), "nav_msgs/msg/Odometry", seconds=3.0)
    assert count >= 15, f"Only {count} odometry messages in 3 s"


def test_custom_ground_truth_carries_sim_time(sim, ros):
    msgs = ros.collect("/wautosim_test/custom_ground_truth", "std_msgs/msg/Float64",
                       count=10, context=sim)
    values = [m.data for m in msgs]
    assert all(v > 0.0 for v in values), values
    assert values[-1] > values[0], f"sim_time did not increase: {values}"


def test_gps_reports_spawn_location(sim, ros, resolve_topic):
    topic = resolve_topic("~/output/test_gps/gps")
    msg = ros.collect(topic, "sensor_msgs/msg/NavSatFix", count=3, context=sim)[-1]
    assert is_finite(msg.latitude, msg.longitude, msg.altitude)
    # 0.0005 deg is roughly 50 m: catches a swapped or missing GPS reference.
    assert abs(msg.latitude - SPAWN_LAT) < 5e-4, msg.latitude
    assert abs(msg.longitude - SPAWN_LON) < 5e-4, msg.longitude


def test_imu_publishes_finite_acceleration(sim, ros, resolve_topic):
    topic = resolve_topic("~/output/test_imu/imu")
    msgs = ros.collect(topic, "sensor_msgs/msg/Imu", count=5, context=sim)
    for msg in msgs:
        a = msg.linear_acceleration
        assert is_finite(a.x, a.y, a.z)
