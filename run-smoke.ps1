# Run only the simulator startup smoke test in Docker (see run-docker-tests.ps1).
param([string]$Container = 'wautosim-dev')

& (Join-Path $PSScriptRoot 'run-docker-tests.ps1') -Container $Container `
    -Target 'tests/smoke/test_simulation_startup.py'
exit $LASTEXITCODE
