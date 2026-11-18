# Integration tests

An integration test checks that components work together correctly. Individual
components may work on their own while their connection still fails.

**Status:** no tests are implemented here yet.

Planned examples include:

- Checking that simulation feedback reaches a ROS subscriber.
- Checking that an input command reaches the simulator through its supported ROS interface.

Tests involving ROS or Chrono run inside the WAutoSim Docker environment. Each
future test must document its required components, setup, and cleanup.

See the [test guide](../README.md) for placement and documentation guidance.
