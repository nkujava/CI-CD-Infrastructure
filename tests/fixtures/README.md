# Test fixtures

Fixtures provide reusable inputs or setup that tests need. This folder is for
small shared input files and shared setup helpers when needed. A fixture might
be a minimal scene configuration or a helper that prepares and cleans up a test
environment.

**Status:** `minimal_scene.yaml` is used by the simulator startup smoke test.

## Simulator examples

One fixture is implemented; the coordinate data remains a future example:

- **[`minimal_scene.yaml`](minimal_scene.yaml)**: one vehicle on flat terrain,
  without extra objects or sensors. The startup smoke test loads it, starts
  WAutoSim, checks that simulation time advances, and shuts the simulator down.
- **`coordinate_cases.json`**: a small set of known latitude/longitude points,
  a reference origin, and their expected local coordinates. A unit test could
  pass these points through the coordinate conversion functions and compare
  the results with the expected values, within a documented numerical tolerance.

The fixture supplies the input or setup; the test contains the checks that
decide whether the behavior is correct.

See the [test guide](../README.md) for the test categories these fixtures support.
