"""
Dev-B (Emre): Generates synthetic measurement data matching the CSV contract
so analysis and plotting pipelines can be developed in parallel with Dev-A.
"""

import csv
import json
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

CONFIG_PATH = Path("config/servers.json")
MOCK_OUTPUT = Path("data/raw_measurements.csv")

CSV_COLUMNS = [
    "timestamp_utc", "server_id", "region", "host", "resolved_ip",
    "run_idx", "success", "error_type", "dns_ms", "tcp_rtt_ms",
    "tls_ms", "http_ttfb_ms", "status_code",
]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def generate_mock_csv(runs_per_server: int = 40, seed: int = 42) -> None:
    random.seed(seed)
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    origin = cfg["origin"]
    c_fiber = cfg["fiber_speed_m_per_s"]

    MOCK_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    start_ts = datetime(2026, 12, 8, 12, 0, 0, tzinfo=timezone.utc)
    step = 0

    with MOCK_OUTPUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()

        for run_idx in range(1, runs_per_server + 1):
            for srv in cfg["servers"]:
                step += 1
                dist_m = haversine_km(origin["lat"], origin["lon"], srv["lat"], srv["lon"]) * 1000
                theo_rtt_ms = max(1.0, (2 * dist_m / c_fiber) * 1000)

                if random.random() < 0.03:
                    writer.writerow({
                        "timestamp_utc": (start_ts + timedelta(seconds=step)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "server_id": srv["id"],
                        "region": srv["region"],
                        "host": srv["host"],
                        "resolved_ip": "",
                        "run_idx": run_idx,
                        "success": 0,
                        "error_type": "timeout",
                        "dns_ms": "",
                        "tcp_rtt_ms": "",
                        "tls_ms": "",
                        "http_ttfb_ms": "",
                        "status_code": "",
                    })
                    continue

                base_rtt = theo_rtt_ms * random.uniform(1.35, 1.55)
                jitter_noise = abs(random.gauss(0, max(1.5, base_rtt * 0.06)))
                tcp_rtt = round(base_rtt + jitter_noise, 2)

                writer.writerow({
                    "timestamp_utc": (start_ts + timedelta(seconds=step)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "server_id": srv["id"],
                    "region": srv["region"],
                    "host": srv["host"],
                    "resolved_ip": f"198.51.100.{10 + run_idx % 5}",
                    "run_idx": run_idx,
                    "success": 1,
                    "error_type": "",
                    "dns_ms": round(random.uniform(2.0, 25.0), 2),
                    "tcp_rtt_ms": tcp_rtt,
                    "tls_ms": round(tcp_rtt * random.uniform(1.0, 1.4), 2),
                    "http_ttfb_ms": round(tcp_rtt + random.uniform(5.0, 45.0), 2),
                    "status_code": 200,
                })


if __name__ == "__main__":
    generate_mock_csv()
    print(f"Mock dataset written to {MOCK_OUTPUT}")
