# Test fixtures

Fixtures provide reusable inputs or setup that tests need. This folder is for
small shared input files and shared setup helpers when needed. A fixture might
be a minimal scene configuration or a helper that prepares and cleans up a test
environment.

## Scenes

Every scene is a WAutoSim master config: one Audi on flat terrain at the same
spawn point, facing north, running headless. They differ only in what they
publish. [`test_topics_and_fixtures.py`](../unit/test_topics_and_fixtures.py)
checks that each one still validates against the WAutoSim config schema.

| File | Used by | Contents |
| --- | --- | --- |
| [`minimal_scene.yaml`](minimal_scene.yaml) | startup smoke test, driver-input test | No sensors or objects; no start signal required. |
| [`ros_core_scene.yaml`](ros_core_scene.yaml) | feedback-topic tests | GPS + IMU, clock, ground-truth odometry at 50 Hz, and a custom ground-truth topic (`std_msgs/msg/Float64` carrying sim time). |
| [`ros_camera_lidar_scene.yaml`](ros_camera_lidar_scene.yaml) | camera/lidar tests | A 320x240 camera and a small 180x8 lidar. |
| [`mock_perception_scene.yaml`](mock_perception_scene.yaml) | object-detection tests | Mock cone 20 m ahead (class 9), mock cone 20 m behind (class 7), ordinary box ahead (not a mock object). |
| [`start_gating_scene.yaml`](start_gating_scene.yaml) | start-gating tests | Ground truth held until a `std_msgs/msg/Bool` on `/wautosim_test/start_signal`. |

Test scenes use only standard ROS messages or Chrono's own
`chrono_ros_interfaces`, except the mock-perception detections, whose message
type comes from WAutoDrive.

## Future example

- **`coordinate_cases.json`**: a small set of known latitude/longitude points,
  a reference origin, and their expected local coordinates. A unit test could
  pass these points through the coordinate conversion functions and compare
  the results with the expected values, within a documented numerical tolerance.

The fixture supplies the input or setup; the test contains the checks that
decide whether the behavior is correct.

See the [test guide](../README.md) for the test categories these fixtures support.
