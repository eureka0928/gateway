# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Locust-based load testing suite for a gateway service's `POST /GitPatSynapse` endpoint. Tests rate limiting, burst detection, connection pool limits, and large payload handling.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Quick headless run via wrapper script
./run_tests.sh <IP> <PORT> [USERS] [DURATION] [--https]
# Examples:
#   ./run_tests.sh 192.168.1.100 8080              # 50 users, 60s, HTTP
#   ./run_tests.sh 10.0.0.5 443 200 120s --https   # 200 users, 120s, HTTPS

# Run with Locust Web UI (port 8089)
locust --host http://<IP>:<PORT>

# Run headless directly
locust --host http://<IP>:<PORT> --headless -u 100 -r 20 --run-time 60s
```

Reports (CSV + HTML) are saved to `./reports/`.

## Architecture

All load test logic lives in `locustfile.py`. There are four user classes with weighted distribution:

| User Class | Weight | Behavior |
|---|---|---|
| `NormalUser` | 3 | Realistic pace (1-3s between requests) |
| `BulkFloodUser` | 3 | Zero-delay max throughput; empty, medium, and large (500KB) payloads |
| `BurstUser` | 2 | 20 rapid requests then 3-8s pause |
| `SlowConnectionUser` | 1 | Holds connections 10-30s with 60s timeout |

HTTP 429, 503, 408, and 413 responses are marked as successes (expected under load). An `on_quitting` listener prints a summary with pass/warn/info verdicts based on failure ratio and latency thresholds.

`run_tests.sh` wraps headless Locust runs with auto-calculated spawn rate (users/5) and timestamped report output.
