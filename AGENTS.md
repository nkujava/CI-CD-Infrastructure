# CI-CD-Infrastructure agent notes

## Purpose and current scope

This repository is the home for WAutoSim simulator tests and future CI/CD
infrastructure. It contains a pytest runner configuration, host-runnable unit
tests, Docker-only integration tests of the simulator's ROS topics, and one
Docker-only startup smoke test. Use `run-docker-tests.ps1` (or `run-smoke.ps1`
for the smoke test alone) for isolated setup from Windows. The current pass/skip
status is recorded in tests/README.md; camera/lidar and mock-perception tests
skip in the current container because of missing prerequisites. Do not describe
skipped or planned checks as passing. See tests/README.md for setup and run commands.

Keep explanations accessible to contributors who are new to testing and DevOps.
Use the standard folder names and explain their meaning in plain language:

- `tests/unit/`: isolated function and rule checks.
- `tests/integration/`: checks of components working together.
- `tests/smoke/`: short simulator startup, progress, and shutdown checks.
- `tests/fixtures/`: small reusable inputs and shared setup helpers.

Deployment is a future goal. Its requirements and implementation are unspecified.
Do not invent CI/CD tools, triggers, packaging, destinations, or rollout mechanisms
without a task defining those requirements. Autonomy driving scenarios are outside
the initial scope.

## Workspace constraints

- Follow the workspace-level instructions and read WAutoSim's own guidance before
  working inside that repository.
- Keep changes scoped to this repository unless the user requests otherwise.
  Do not modify other repositories or their submodules as a side effect.
- Commit and push only when the user asks. Keep commit messages short.
- Do not use conda for WAutoSim. Its PyChrono is built from source in Docker.
- Run Linux/ROS/Chrono work in the WAutoSim Docker container, not on Windows.
- Ask before initializing WAutoSim submodules; the download is large.
- Do not write code in `chrono-wisc` for WAutoSim's sake or push to its `upstream`.
- Keep large meshes, drone scans, recordings, and generated simulation data out
  of Git. Keep shared test inputs small and portable.

## Documentation checks

Keep relative links valid and each test folder's purpose clear. For documentation
changes, inspect the diff and links; do not claim that simulator tests were run.
