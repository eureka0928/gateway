"""
Gateway Load Test — POST /GitPatSynapse

Usage:
    # Web UI (recommended):
    locust --host http://TARGET_IP:PORT

    # Headless:
    locust --host http://TARGET_IP:PORT --headless -u 100 -r 20 --run-time 60s

    # Heavy bulk:
    locust --host http://TARGET_IP:PORT --headless -u 500 -r 50 --run-time 120s
"""

import random
import string
import time
from locust import HttpUser, task, between, constant, events


ENDPOINT = "/GitPatSynapse"
REQUEST_TIMEOUT = 5  # seconds — drop slow connections fast, keep throughput high


# ---------------------------------------------------------------------------
# 1. Fast flood — zero delay, small payloads, short timeout
# ---------------------------------------------------------------------------
class FastFloodUser(HttpUser):
    """Max throughput with minimal payload and aggressive timeouts."""

    weight = 7
    wait_time = constant(0)

    @task(8)
    def flood_empty_body(self):
        with self.client.post(
            ENDPOINT, json={}, name="FLOOD POST (empty)",
            catch_response=True, timeout=REQUEST_TIMEOUT,
        ) as resp:
            if resp.status_code in (429, 503):
                resp.success()

    @task(2)
    def flood_with_payload(self):
        payload = {
            "id": random.randint(1, 100000),
            "data": "x" * random.choice([100, 1000]),
        }
        with self.client.post(
            ENDPOINT, json=payload, name="FLOOD POST (payload)",
            catch_response=True, timeout=REQUEST_TIMEOUT,
        ) as resp:
            if resp.status_code in (429, 503):
                resp.success()


# ---------------------------------------------------------------------------
# 2. Normal — realistic pace, one request at a time
# ---------------------------------------------------------------------------
class NormalUser(HttpUser):
    """Simulates normal client traffic hitting POST /GitPatSynapse."""

    weight = 2
    wait_time = between(0.5, 1.5)

    @task
    def post_synapse(self):
        self.client.post(ENDPOINT, json={}, name="POST /GitPatSynapse",
                         timeout=REQUEST_TIMEOUT)


# ---------------------------------------------------------------------------
# 3. Burst — sends N requests in a tight loop, then pauses
# ---------------------------------------------------------------------------
class BurstUser(HttpUser):
    """Sends bursts of 10 rapid requests then short pause."""

    weight = 1
    wait_time = between(1, 3)

    @task
    def burst(self):
        for _ in range(10):
            with self.client.post(
                ENDPOINT, json={}, name="BURST POST (batch of 10)",
                catch_response=True, timeout=REQUEST_TIMEOUT,
            ) as resp:
                if resp.status_code in (429, 503):
                    resp.success()


# ---------------------------------------------------------------------------
# Summary on exit
# ---------------------------------------------------------------------------
@events.quitting.add_listener
def on_quitting(environment, **kwargs):
    stats = environment.stats.total
    total = stats.num_requests + stats.num_failures
    if total == 0:
        print("\n[!] No requests were made — check your --host URL.")
        return

    fail_pct = stats.fail_ratio * 100
    print(f"\n{'='*50}")
    print(f"  RESULTS: {total} requests | {fail_pct:.1f}% failed")
    print(f"{'='*50}")
    print(f"  Median response time: {stats.median_response_time} ms")
    print(f"  95th percentile:      {stats.get_response_time_percentile(0.95):.0f} ms")
    print(f"  99th percentile:      {stats.get_response_time_percentile(0.99):.0f} ms")
    print(f"  Max response time:    {stats.max_response_time:.0f} ms")
    print(f"  Requests/s:           {stats.total_rps:.1f}")
    print(f"{'='*50}")

    if stats.fail_ratio > 0.50:
        print("  [PASS] Gateway is rejecting bulk traffic.")
    elif stats.fail_ratio > 0.10:
        print("  [WARN] Some requests failing — check rate limits.")
    else:
        print("  [INFO] Server accepted most requests — may need stricter limits.")

    avg = stats.avg_response_time
    if avg > 2000:
        print(f"  [SLOW] Avg {avg:.0f}ms — server is slowing down under load.")
    elif avg > 500:
        print(f"  [DEGRADED] Avg {avg:.0f}ms — noticeable latency increase.")
    else:
        print(f"  [FAST] Avg {avg:.0f}ms — server is handling load well.")
