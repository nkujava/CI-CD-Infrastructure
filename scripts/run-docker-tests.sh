#!/usr/bin/env bash
# Invoked by run-docker-tests.ps1 in a unique temporary directory inside Docker.
# Arguments are passed to pytest (default: all tests).
set -eo pipefail
run_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case "$run_dir" in
  /tmp/wautosim-test-*) ;;
  *) echo 'This helper must run in the temporary directory created by run-docker-tests.ps1.' >&2; exit 1 ;;
esac

source /home/wautosim/chrono_deps_ws/install/setup.bash
unset CYCLONEDDS_URI
export PYTHONDONTWRITEBYTECODE=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export ROS_LOG_DIR="$run_dir/ros-logs"
export XDG_CACHE_HOME="$run_dir/cache"
export TMPDIR="$run_dir/tmp"
# Isolate test ROS traffic: the container uses host networking, so other ROS
# processes on this machine could otherwise see (or publish to) test topics.
export ROS_DOMAIN_ID=$(( (RANDOM % 100) + 1 ))
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
mkdir -p "$TMPDIR" "$ROS_LOG_DIR" "$XDG_CACHE_HOME"

# Import the mounted simulator sources without editable installs, which can
# write package metadata into the source checkout.
sim_root=/home/wautosim/wautosim
for package in wauto_sim_geo wauto_sim_config wauto_sim_chrono_runner; do
    test -d "$sim_root/$package/src" || { echo "Missing simulator source: $package" >&2; exit 1; }
    export PYTHONPATH="$sim_root/$package/src${PYTHONPATH:+:$PYTHONPATH}"
done
# Mock object detection node (pure ROS; run from source, no colcon build).
mock_perception="$sim_root/ros_supporting_packages/mock_perception_sim"
if test -d "$mock_perception"; then
    export PYTHONPATH="$mock_perception:$PYTHONPATH"
fi

cd "$run_dir"
python3 -m venv --system-site-packages "$run_dir/venv"
test_python="$run_dir/venv/bin/python"
"$test_python" -m pip install --disable-pip-version-check --no-cache-dir \
    -r requirements-test.txt 'numpy' 'pydantic>=2.0' 'PyYAML>=6.0'
if [ "$#" -eq 0 ]; then set -- tests; fi
echo "ROS_DOMAIN_ID=$ROS_DOMAIN_ID; running pytest $*"
"$test_python" -m pytest "$@" -v --basetemp="$run_dir/pytest-tmp"
