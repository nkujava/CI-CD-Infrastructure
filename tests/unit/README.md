# Unit tests

A unit test checks an individual function or rule in isolation. A failure should
help identify the particular behavior that is wrong.
Planned examples include:

- Accepting valid configuration values and rejecting invalid ones.
- Saving and loading a configuration without changing its meaning.
- Converting coordinates and checking the result against known values.

These examples can run without launching the simulator, ROS, or Chrono once the
required Python packages and test runner are configured.

See the [test guide](../README.md) for placement and documentation guidance.
