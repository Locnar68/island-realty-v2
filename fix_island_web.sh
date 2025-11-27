#!/usr/bin/env bash
set -e

echo "=== Stopping island-realty-web ==="
sudo systemctl stop island-realty-web || true

echo "=== Stopping supervisor (property-bot & friends) ==="
if command -v supervisorctl >/dev/null 2>&1; then
  sudo supervisorctl stop all || true
else
  echo "supervisorctl not found, skipping supervisor stop"
fi

echo "=== Killing anything on port 5000 ==="
PIDS="$(sudo lsof -t -i :5000 || true)"
if [ -n "$PIDS" ]; then
  echo "Killing PIDs on :5000 -> $PIDS"
  sudo kill -9 $PIDS || true
else
  echo "No processes on :5000"
fi

echo "=== Checking port 5000 is free ==="
sudo lsof -i :5000 || echo "OK: nothing on :5000"

echo "=== Starting island-realty-web ==="
sudo systemctl start island-realty-web

sleep 3

echo "=== island-realty-web status ==="
sudo systemctl status island-realty-web --no-pager || true

echo "=== What is now listening on :5000 ==="
sudo lsof -i :5000 || echo "Nothing listening on :5000 (this would be bad)"

echo "=== Full command line of whatever is on :5000 ==="
PID_ON_5000="$(sudo lsof -t -i :5000 || true)"
if [ -n "$PID_ON_5000" ]; then
  ps -p "$PID_ON_5000" -o pid,cmd
else
  echo "No PID on :5000"
fi
