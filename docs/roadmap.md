# Roadmap

The current milestone provides a documented home for tests and a local pytest
runner configuration, unit tests, ROS topic integration tests, and a simulator
startup smoke test validated in the WAutoSim Docker environment. A Windows
launcher handles temporary setup and cleanup. No CI/CD automation is implemented yet.

Container prerequisites still missing for full coverage: NVIDIA OptiX
(`libnvoptix.so.1`) for camera/lidar tests, and WAutoDrive's
`wauto_perception_msgs` for the mock object-detection test.

Future work:

- Add simulator tests within the established unit, integration, and smoke categories.
- Introduce CI/CD according to the project's requirements when provided.
- Support deployment later; its requirements and approach remain to be defined.

CI/CD tools, workflow triggers, hosting, packaging, deployment destinations, and rollout
mechanisms are intentionally unspecified until the project requirements are known.
