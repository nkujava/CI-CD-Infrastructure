param([string]$Container = 'wautosim-dev')

$ErrorActionPreference = 'Stop'
$repoRoot = $PSScriptRoot
$runDirectory = '/tmp/wautosim-test-' + [guid]::NewGuid().ToString('N')
$startedHere = $false
$temporaryFilesCreated = $false
$result = 1

function Invoke-DockerChecked {
    param([string[]]$DockerArguments)
    & docker @DockerArguments
    if ($LASTEXITCODE -ne 0) { throw "Docker command failed: docker $($DockerArguments -join ' ')" }
}

try {
    Invoke-DockerChecked @('info', '--format', '{{.OSType}}')
    $running = & docker inspect --format '{{.State.Running}}' $Container
    if ($LASTEXITCODE -ne 0) {
        throw "Container '$Container' does not exist. Set up the WAutoSim development container first."
    }
    if ($running.Trim() -ne 'true') {
        Invoke-DockerChecked @('start', $Container)
        $startedHere = $true
    }

    Write-Host 'Preparing temporary smoke-test files...'
    Invoke-DockerChecked @('exec', $Container, 'mkdir', '-p', $runDirectory)
    $temporaryFilesCreated = $true
    foreach ($item in @('tests', 'pytest.ini', 'requirements-test.txt')) {
        Invoke-DockerChecked @('cp', (Join-Path $repoRoot $item), "${Container}:${runDirectory}/")
    }
    Invoke-DockerChecked @('cp', (Join-Path $repoRoot 'scripts/run-smoke.sh'), "${Container}:${runDirectory}/run-smoke.sh")

    # -i loads the image's existing Chrono/ROS shell environment; no terminal needed.
    & docker exec -e PYTHONDONTWRITEBYTECODE=1 $Container bash -i "$runDirectory/run-smoke.sh"
    $result = $LASTEXITCODE
}
catch {
    Write-Host $_ -ForegroundColor Red
    Write-Host 'Docker Desktop must be running with its Linux engine available.'
}
finally {
    # Only the unique directory created by this invocation can be removed.
    if ($temporaryFilesCreated -and $runDirectory -match '^/tmp/wautosim-test-[a-f0-9]{32}$') {
        # docker cp creates root-owned directories; only cleanup needs root.
        & docker exec --user root $Container rm -rf -- $runDirectory
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Could not clean temporary directory $runDirectory."
            if ($result -eq 0) { $result = 1 }
        }
    }
    if ($startedHere) {
        & docker stop $Container
        if ($LASTEXITCODE -ne 0 -and $result -eq 0) { $result = 1 }
    }
}
exit $result
