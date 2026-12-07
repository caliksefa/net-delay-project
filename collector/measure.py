"""
Dev-A (Sefa): Core network delay measurement engine.
Measures DNS, TCP connect (RTT proxy), TLS handshake, and HTTP TTFB
using low-level sockets for phase-level timing accuracy.
"""

import csv
import json
import socket
import ssl
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONFIG_PATH = Path("config/servers.json")
OUTPUT_CSV = Path("data/raw_measurements.csv")

CSV_COLUMNS = [
    "timestamp_utc",
    "server_id",
    "region",
    "host",
    "resolved_ip",
    "run_idx",
    "success",
    "error_type",
    "dns_ms",
    "tcp_rtt_ms",
    "tls_ms",
    "http_ttfb_ms",
    "status_code",
]


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def measure_single_probe(
    server: dict[str, Any], run_idx: int, timeout: float = 5.0
) -> dict[str, Any]:
    """Run one DNS -> TCP -> TLS -> HTTP TTFB probe against a target server."""
    record: dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "server_id": server["id"],
        "region": server["region"],
        "host": server["host"],
        "resolved_ip": "",
        "run_idx": run_idx,
        "success": 0,
        "error_type": "",
        "dns_ms": "",
        "tcp_rtt_ms": "",
        "tls_ms": "",
        "http_ttfb_ms": "",
        "status_code": "",
    }
    # TODO (Dev-A):
    # 1. Measure DNS via socket.getaddrinfo() with time.perf_counter()
    # 2. Open AF_INET SOCK_STREAM, measure connect() -> tcp_rtt_ms
    # 3. Wrap with ssl.create_default_context(), measure handshake -> tls_ms
    # 4. Send HTTP/1.1 GET (Connection: close), measure recv(1) -> http_ttfb_ms
    # 5. Parse status_code and record error_type on socket.timeout / OSError / ssl.SSLError
    return record


def run_experiment(runs_override: int | None = None) -> None:
    cfg = load_config()
    exp = cfg["experiment"]
    runs = runs_override if runs_override is not None else exp["runs_per_server"]
    delay_s = exp["delay_between_s"]
    timeout_s = exp["timeout_s"]

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()

        for run_idx in range(1, runs + 1):
            for server in cfg["servers"]:
                row = measure_single_probe(server, run_idx, timeout=timeout_s)
                writer.writerow(row)
                time.sleep(delay_s)


if __name__ == "__main__":
    run_experiment(runs_override=5)
