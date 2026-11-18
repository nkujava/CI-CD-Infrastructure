#!/usr/bin/env bash
# Invoked by run-smoke.ps1 in a unique temporary directory inside Docker.
set -eo pipefail
run_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case "$run_dir" in
  /tmp/wautosim-test-*) ;;
  *) echo 'This helper must run in the temporary directory created by run-smoke.ps1.' >&2; exit 1 ;;
esac

source /home/wautosim/chrono_deps_ws/install/setup.bash
unset CYCLONEDDS_URI
export PYTHONDONTWRITEBYTECODE=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export ROS_LOG_DIR="$run_dir/ros-logs"
export XDG_CACHE_HOME="$run_dir/cache"
export TMPDIR="$run_dir/tmp"
mkdir -p "$TMPDIR" "$ROS_LOG_DIR" "$XDG_CACHE_HOME"

# Import the mounted simulator sources without editable installs, which can
# write package metadata into the source checkout.
sim_root=/home/wautosim/wautosim
for package in wauto_sim_geo wauto_sim_config wauto_sim_chrono_runner; do
    test -d "$sim_root/$package/src" || { echo "Missing simulator source: $package" >&2; exit 1; }
    export PYTHONPATH="$sim_root/$package/src${PYTHONPATH:+:$PYTHONPATH}"
done

cd "$run_dir"
python3 -m venv --system-site-packages "$run_dir/venv"
test_python="$run_dir/venv/bin/python"
"$test_python" -m pip install --disable-pip-version-check --no-cache-dir \
    -r requirements-test.txt 'numpy' 'pydantic>=2.0' 'PyYAML>=6.0'
"$test_python" -m pytest tests/smoke/test_simulation_startup.py -v \
    --basetemp="$run_dir/pytest-tmp"
