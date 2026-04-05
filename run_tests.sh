#!/usr/bin/env bash
# Gateway Load Test Runner
#
# Usage:
#   ./run_tests.sh <IP> <PORT> [USERS] [DURATION] [--https]
#
# Examples:
#   ./run_tests.sh 192.168.1.100 8080              # 50 users, 60s, HTTP
#   ./run_tests.sh 10.0.0.5 443 200 120s --https   # 200 users, 120s, HTTPS
#   ./run_tests.sh 127.0.0.1 3000 500 5m           # 500 users, 5 min

set -euo pipefail

if ! command -v locust &>/dev/null; then
    echo "Error: locust is not installed. Run: pip install -r requirements.txt"
    exit 1
fi

IP="${1:?Usage: ./run_tests.sh <IP> <PORT> [USERS] [DURATION] [--https]}"
PORT="${2:?Usage: ./run_tests.sh <IP> <PORT> [USERS] [DURATION] [--https]}"
USERS="${3:-50}"
DURATION="${4:-60s}"

SCHEME="http"
for arg in "$@"; do
    [[ "$arg" == "--https" ]] && SCHEME="https"
done

SPAWN_RATE=$(( USERS / 5 > 0 ? USERS / 5 : 1 ))
HOST="${SCHEME}://${IP}:${PORT}"
REPORT_DIR="./reports"
mkdir -p "$REPORT_DIR"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

echo "============================================"
echo "  Gateway Load Test"
echo "  Target:     $HOST"
echo "  Users:      $USERS"
echo "  Spawn rate: $SPAWN_RATE/s"
echo "  Duration:   $DURATION"
echo "============================================"
echo ""

locust --host "$HOST" --headless \
    -u "$USERS" -r "$SPAWN_RATE" \
    --run-time "$DURATION" \
    --csv "${REPORT_DIR}/loadtest_${TIMESTAMP}" \
    --html "${REPORT_DIR}/loadtest_${TIMESTAMP}.html" \
    2>&1

echo ""
echo "Reports saved to: ${REPORT_DIR}/"
echo "  CSV files  — import into spreadsheets"
echo "  HTML files — open in browser for charts"
