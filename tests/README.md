# Simulator tests

## Where a test belongs

| Category | Meaning | Planned example |
| --- | --- | --- |
| [Unit](unit/) | Check one function or rule in isolation. | Reject an invalid configuration value. |
| [Integration](integration/) | Check that components work together. | Observe simulator feedback through ROS. |
| [Smoke](smoke/) | Make a short, basic check that the system works. | Start the simulator, confirm progress, and shut it down. |
| [Fixtures](fixtures/) | Provide reusable inputs or setup for tests. | A small configuration shared by several tests. |

Choose a folder by the behavior being checked. Fixtures support tests; they are
not a separate category of behavior checks.

## Adding tests later

Give each test a descriptive name and document what it checks, what it needs to
run, and what counts as success or failure. Name files `test_*.py` and test
functions `test_*` so pytest can discover them. Use Python `assert` statements
to check expected results. Document additional dependencies alongside each test.

Shared pytest setup functions belong in a `conftest.py` at the narrowest directory
that needs them. Keep reusable data in `fixtures/`; pytest does not automatically
load setup functions merely because they are placed in that folder.

## Running tests

Use Python 3.10 or newer. Run the following commands from the
`CI-CD-Infrastructure` repository root.

### Windows PowerShell: lightweight tests

Create an isolated Python environment and install the runner once:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
```

Run unit tests (the default):

```powershell
.\.venv\Scripts\python.exe -m pytest
```

No environment activation is required. This installs pytest only, not WAutoSim,
ROS, or Chrono. Future tests will need their documented application dependencies.

### WAutoSim Docker environment

For ROS/Chrono tests, make this repository available inside the existing WAutoSim
container, enter its configured ROS/Chrono shell, and change to this repository's
directory there. Use the Python interpreter that already has access to ROS and
PyChrono. Install the test requirements using that environment's supported package
installation procedure; do not create an isolated environment that hides those
dependencies or install a separate PyChrono distribution.

Then select the required category explicitly:

```bash
python3 -m pytest tests/integration
python3 -m pytest tests/smoke
```

The runner does not start Docker or the simulator automatically. Future tests
must provide their own setup and cleanup. Running `python3 -m pytest tests`
selects all categories and is intended for an environment with all prerequisites.

### Useful options

Append these options to the pytest command above:

| Option | Purpose |
| --- | --- |
| `--collect-only` | List tests without executing their test bodies; collection can still import modules. |
| `-v` | Show individual test names and outcomes. |
| `-k coordinate` | Select tests whose names match `coordinate`. |
| `--junitxml=reports/results.xml` | Save a machine-readable test report. |

You can also pass a specific test file path. Generated reports and Python caches
are ignored by Git.

### Reading results

Pytest reports passed, failed, skipped, and errored tests. Failures show the
assertion and values involved. Exit code `0` indicates a successful run, `1`
indicates test failures, and `5` means no tests were collected. Other nonzero
codes indicate interruption or runner errors.

**Current status:** unit tests are empty, so the default run returns exit code `5`.
One [startup smoke test](smoke/README.md) launches the real simulator inside Docker;
it skips outside that environment. A skipped test is not a passing simulation run.
Follow its guide for exact container setup and execution commands.

Reference: [pytest configuration](https://docs.pytest.org/en/stable/reference/customize.html)
and [exit codes](https://docs.pytest.org/en/stable/reference/exit-codes.html).

Configuration and geometry checks can be isolated from ROS and Chrono. Tests that
exercise ROS or Chrono must use the WAutoSim Docker environment. Keep any shared
inputs small, and use temporary locations for generated outputs instead of
changing source files or shared inputs.

This collection targets the simulator itself. Testing an autonomy stack's driving
performance is outside the initial scope.
