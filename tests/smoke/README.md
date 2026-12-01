# Smoke tests

A smoke test is a short check that the system's basic operation works. It catches
major problems quickly; it does not prove that every feature is correct.

**Status:** `test_simulation_startup.py` and the Windows launcher have passed
against the real WAutoSim Docker container. Temporary-directory cleanup was verified.

The test loads [`minimal_scene.yaml`](../fixtures/minimal_scene.yaml): one Audi,
flat terrain, no sensors or extra objects, and no start-signal requirement.
It runs headless (no graphics window). It passes only if the runner logs at least
one second of simulation time within 60 seconds, then exits with code zero and
its shutdown message within 15 seconds of an interrupt. It does not check vehicle
motion, sensor output, or ROS message delivery. Missing simulator dependencies
inside Docker cause a failure; running outside Linux Docker produces a skip.

## Run the test

Start Docker Desktop's Linux engine. The existing `wautosim-dev` container must
already have Chrono, ROS, `chrono_ros_interfaces`, and the WAutoSim source mount.
Internet access is needed to download missing Python test dependencies.

From the `CICD` workspace directory, run this single command in PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\CI-CD-Infrastructure\run-smoke.ps1
```

The execution-policy option applies only to this PowerShell process, not your
saved Windows policy. No interactive container shell is needed. File paths are
resolved relative to the script, so it can also be invoked by its absolute path.

`run-smoke.ps1` calls the general launcher `run-docker-tests.ps1` with this test
as its target; the steps below apply to both. The general launcher also puts the
mock-perception package source on `PYTHONPATH` and uses a random `ROS_DOMAIN_ID`
with discovery limited to the local machine, so test topics stay private.

The launcher:

1. Starts the existing container if stopped; it does not build or recreate it.
2. Copies tests into a unique `/tmp/wautosim-test-...` directory.
3. Creates a temporary Python environment with access to existing system packages.
4. Installs missing test dependencies there and imports the mounted simulator
   sources through process-local `PYTHONPATH`, without editable installs.
5. Sources the Chrono message workspace and clears `CYCLONEDDS_URI` only for this
   run, using Cyclone DDS defaults instead of the missing WAutoDrive XML file.
6. Runs the smoke test and displays the result, then removes temporary files,
   packages, and logs on both success and failure.
7. Stops the container only if this invocation started it.

The launcher does not edit simulator source, shell profiles, Compose settings, or
system Python packages. Python bytecode writes to the source mount are disabled;
ROS logs and caches are directed into the temporary directory. Docker itself may
retain its normal execution metadata. Cleanup uses root only to delete the unique
temporary directory because `docker cp` creates root-owned folders. The test and
package installation run as the container's normal user.

A successful run returns exit code zero; test, setup, or cleanup failures return
a nonzero code. Missing Python dependencies may download again on each run because
the environment is disposable. This launcher does not promise cleanup after a
Docker crash or forced termination of PowerShell.

The test stops its simulator process group even on failure and includes simulator
logs in assertion failures. Copy terminal output before closing it if you need a
record; temporary log files are removed after the run.

Simulator checks run inside the WAutoSim Docker environment. Future tests should
document their prerequisites, have a bounded duration, and clean up processes
they start, including after failure.

See the [test guide](../README.md) for placement and documentation guidance.
