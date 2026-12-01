"""Check that GPU-rendered sensors (camera and lidar) publish over ROS.

Scene: fixtures/ros_camera_lidar_scene.yaml (a 320x240 camera and a small lidar).
Needs: the WAutoSim Docker container with an NVIDIA GPU and NVIDIA's OptiX driver
library (`libnvoptix.so.1`); Chrono::Sensor renders camera and lidar with OptiX.
Skipped when either is missing. Docker Desktop on WSL2 can expose the GPU
(`nvidia-smi` works) without exposing OptiX, so both are checked.
Pass: the image has the configured size and a consistent byte length, and the
lidar point cloud is non-empty with x/y/z fields.
"""

import ctypes
import shutil
import subprocess

import pytest


def _missing_gpu_support() -> str | None:
    """Return why GPU sensors cannot run here, or None if they can."""
    if shutil.which("nvidia-smi") is None or \
            subprocess.run(["nvidia-smi", "-L"], capture_output=True).returncode != 0:
        return "No NVIDIA GPU visible in the container."
    try:
        ctypes.CDLL("libnvoptix.so.1")
    except OSError:
        return ("GPU is visible but the OptiX driver library (libnvoptix.so.1) is not "
                "available in the container, so Chrono cannot render camera/lidar.")
    return None


@pytest.fixture(scope="module")
def sim(launch_simulator):
    reason = _missing_gpu_support()
    if reason:
        pytest.skip(reason)
    return launch_simulator("ros_camera_lidar_scene.yaml")


def test_camera_publishes_images_of_configured_size(sim, ros, resolve_topic):
    topic = resolve_topic("~/output/test_camera/image")
    msg = ros.collect(topic, "sensor_msgs/msg/Image", count=2, timeout=40, context=sim)[-1]
    assert (msg.width, msg.height) == (320, 240)
    assert msg.step >= msg.width * 3, f"step={msg.step} too small for {msg.width} px"
    assert len(msg.data) == msg.step * msg.height
    assert msg.encoding, "Image encoding is empty"


def test_lidar_publishes_point_cloud(sim, ros, resolve_topic):
    topic = resolve_topic("~/output/test_lidar/points")
    msg = ros.collect(topic, "sensor_msgs/msg/PointCloud2", count=2, timeout=40,
                      context=sim)[-1]
    assert msg.width * msg.height > 0, "Point cloud has no points"
    assert len(msg.data) == msg.row_step * msg.height
    names = {f.name for f in msg.fields}
    assert {"x", "y", "z"} <= names, f"Point fields: {sorted(names)}"
