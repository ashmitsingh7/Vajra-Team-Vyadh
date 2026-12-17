#!/usr/bin/env bash
set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${VAJRA_WORKSPACE:-$HOME/vajra_ws}"
LOWER_PORT="${1:-/dev/ttyUSB0}"
UPPER_PORT="${2:-/dev/ttyUSB1}"
TIMEOUT_MS="${3:-0}"
WEB_PORT="${VAJRA_WEB_PORT:-8088}"

if [ -f /opt/ros/jazzy/setup.bash ]; then
  source /opt/ros/jazzy/setup.bash
elif [ -f /opt/ros/humble/setup.bash ]; then
  source /opt/ros/humble/setup.bash
else
  echo "ROS 2 Humble or Jazzy was not found under /opt/ros." >&2
  exit 1
fi

mkdir -p "$WORKSPACE/src"
for package in arm_bringup controls custom_msg ros_bt test_pubsub; do
  ln -sfn "$PROJECT_DIR/src/$package" "$WORKSPACE/src/$package"
done

cd "$WORKSPACE"
colcon build --symlink-install
source install/setup.bash

ros2 launch arm_bringup arm.launch.py \
  lower_serial_port:="$LOWER_PORT" \
  upper_serial_port:="$UPPER_PORT" \
  serial_baud:=115200 \
  communication_timeout_ms:="$TIMEOUT_MS" \
  web_port:="$WEB_PORT" &
LAUNCH_PID=$!

cleanup() {
  kill "$LAUNCH_PID" 2>/dev/null || true
  wait "$LAUNCH_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Waiting for Vajra web control..."
for _ in $(seq 1 100); do
  if curl -fsS "http://127.0.0.1:$WEB_PORT/" >/dev/null 2>&1; then
    break
  fi
  sleep 0.1
done

if ! curl -fsS "http://127.0.0.1:$WEB_PORT/" >/dev/null 2>&1; then
  echo "Web control did not start on port $WEB_PORT." >&2
  exit 1
fi

echo "Opening http://127.0.0.1:$WEB_PORT/"
if command -v xdg-open >/dev/null 2>&1; then
  xdg-open "http://127.0.0.1:$WEB_PORT/" >/dev/null 2>&1 &
elif command -v firefox >/dev/null 2>&1; then
  firefox "http://127.0.0.1:$WEB_PORT/" >/dev/null 2>&1 &
else
  echo "Open http://127.0.0.1:$WEB_PORT/ manually."
fi

wait "$LAUNCH_PID"
