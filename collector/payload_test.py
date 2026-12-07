"""
Dev-A (Sefa): Question A4 reproduction (500 kB request / 2 kB response).
Measures:
  1. Baseline TCP RTT to the payload test endpoint (speed.cloudflare.com)
  2. Empirical 500 kB upload request time and 2 kB download response time
  3. Steady-state uplink / downlink throughput (2 MB probe) to compute
     theoretical transmission delay d_trans = L / R.

Output CSV contract: data/payload_measurements.csv
"""

import argparse
import csv
import http.client
import json
import socket
import ssl
import time
from datetime import datetime, timezone
from pathlib import Path

import certifi

CONFIG_PATH = Path("config/servers.json")
OUTPUT_CSV = Path("data/payload_measurements.csv")

ENDPOINT_HOST = "speed.cloudflare.com"
ENDPOINT_PORT = 443
THROUGHPUT_PROBE_BYTES = 4 * 1024 * 1024  # 4 MiB for steady-state R estimation

CSV_COLUMNS = [
    "timestamp_utc",
    "trial_idx",
    "endpoint_host",
    "baseline_tcp_rtt_ms",
    "request_bytes",
    "response_bytes",
    "req_500kb_total_ms",
    "resp_2kb_total_ms",
    "probe_uplink_mbps",
    "probe_downlink_mbps",
    "theo_d_trans_req_ms",
    "theo_d_trans_resp_ms",
    "success",
    "error_type",
]


def load_a4_sizes(path: Path = CONFIG_PATH) -> tuple[int, int]:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    a4 = cfg["question_a4"]
    return int(a4["request_bytes"]), int(a4["response_bytes"])


def make_ssl_context() -> ssl.SSLContext:
    return ssl.create_default_context(cafile=certifi.where())


def measure_tcp_rtt_ms(host: str, port: int, timeout: float = 5.0) -> float:
    ip = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        t0 = time.perf_counter()
        sock.connect((ip, port))
        return (time.perf_counter() - t0) * 1000.0
    finally:
        sock.close()


def timed_upload_ms(
    conn: http.client.HTTPSConnection, payload: bytes
) -> float:
    headers = {
        "Content-Type": "application/octet-stream",
        "Content-Length": str(len(payload)),
        "User-Agent": "NetDelayLab-A4/1.0",
    }
    t0 = time.perf_counter()
    conn.request("POST", "/__up", body=payload, headers=headers)
    resp = conn.getresponse()
    resp.read()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if resp.status >= 400:
        raise RuntimeError(f"Upload HTTP {resp.status}")
    return elapsed_ms


def timed_download_ms(
    conn: http.client.HTTPSConnection, num_bytes: int
) -> tuple[float, int]:
    headers = {"User-Agent": "NetDelayLab-A4/1.0"}
    t0 = time.perf_counter()
    conn.request("GET", f"/__down?bytes={num_bytes}", headers=headers)
    resp = conn.getresponse()
    body = resp.read()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if resp.status >= 400:
        raise RuntimeError(f"Download HTTP {resp.status}")
    return elapsed_ms, len(body)


def run_trial(
    trial_idx: int,
    req_bytes: int,
    resp_bytes: int,
    timeout: float = 15.0,
) -> dict:
    row = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "trial_idx": trial_idx,
        "endpoint_host": ENDPOINT_HOST,
        "baseline_tcp_rtt_ms": "",
        "request_bytes": req_bytes,
        "response_bytes": resp_bytes,
        "req_500kb_total_ms": "",
        "resp_2kb_total_ms": "",
        "probe_uplink_mbps": "",
        "probe_downlink_mbps": "",
        "theo_d_trans_req_ms": "",
        "theo_d_trans_resp_ms": "",
        "success": 0,
        "error_type": "",
    }

    payload_req = b"A" * req_bytes
    payload_bw = b"B" * THROUGHPUT_PROBE_BYTES
    conn: http.client.HTTPSConnection | None = None

    try:
        # 1. Baseline TCP RTT
        rtt_ms = measure_tcp_rtt_ms(
            ENDPOINT_HOST, ENDPOINT_PORT, timeout=timeout
            )
        row["baseline_tcp_rtt_ms"] = round(rtt_ms, 3)

        # Open a warm keep-alive HTTPS connection
        conn = http.client.HTTPSConnection(
            ENDPOINT_HOST, ENDPOINT_PORT,
            timeout=timeout, context=make_ssl_context()
        )
        conn.connect()

        # Warm-up 1-byte request to measure warm RTT on this connection
        warm_rtt_ms, _ = timed_download_ms(conn, 1)

        # 2. Measure actual 500 kB request & 2 kB response transfers
        req_ms = timed_upload_ms(conn, payload_req)
        resp_ms, got_bytes = timed_download_ms(conn, resp_bytes)
        if got_bytes != resp_bytes:
            raise RuntimeError(f"Expected {resp_bytes}B, received {got_bytes}B")

        # 3. Estimate steady-state R_up and R_down using 4 MiB transfers
        up_probe_ms = timed_upload_ms(conn, payload_bw)
        down_probe_ms, _ = timed_download_ms(conn, THROUGHPUT_PROBE_BYTES)

        # Subtract warm RTT (bounded so denominator never collapses)
        up_net_s = max(up_probe_ms - min(warm_rtt_ms, up_probe_ms * 0.5), 1.0) / 1000.0
        down_net_s = max(down_probe_ms - min(warm_rtt_ms, down_probe_ms * 0.5), 1.0) / 1000.0

        uplink_mbps = (THROUGHPUT_PROBE_BYTES * 8) / (up_net_s * 1e6)
        downlink_mbps = (THROUGHPUT_PROBE_BYTES * 8) / (down_net_s * 1e6)

        # Theoretical d_trans = L / R (ms)
        theo_req_ms = ((req_bytes * 8) / (uplink_mbps * 1e6)) * 1000.0
        theo_resp_ms = ((resp_bytes * 8) / (downlink_mbps * 1e6)) * 1000.0

        row["req_500kb_total_ms"] = round(req_ms, 3)
        row["resp_2kb_total_ms"] = round(resp_ms, 3)
        row["probe_uplink_mbps"] = round(uplink_mbps, 2)
        row["probe_downlink_mbps"] = round(downlink_mbps, 2)
        row["theo_d_trans_req_ms"] = round(theo_req_ms, 3)
        row["theo_d_trans_resp_ms"] = round(theo_resp_ms, 3)
        row["success"] = 1
        return row

    except socket.timeout:
        row["error_type"] = "timeout"
        return row
    except Exception as exc:
        row["error_type"] = type(exc).__name__
        return row
    finally:
        if conn is not None:
            try:
                conn.close()
            except OSError:
                pass


def run_payload_experiment(trials: int = 10, delay_s: float = 1.0) -> None:
    req_bytes, resp_bytes = load_a4_sizes()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()

        for i in range(1, trials + 1):
            row = run_trial(i, req_bytes, resp_bytes)
            writer.writerow(row)
            f.flush()

            if row["success"] == 1:
                print(
                    f"[{i:>2}/{trials}] rtt={row['baseline_tcp_rtt_ms']:>6}ms | "
                    f"500kB_up={row['req_500kb_total_ms']:>7}ms (theo d_trans={row['theo_d_trans_req_ms']:>6}ms, "
                    f"R_up={row['probe_uplink_mbps']:>5}Mbps) | "
                    f"2kB_dn={row['resp_2kb_total_ms']:>6}ms (theo d_trans={row['theo_d_trans_resp_ms']:>5}ms, "
                    f"R_dn={row['probe_downlink_mbps']:>5}Mbps)",
                    flush=True,
                )
            else:
                print(f"[{i:>2}/{trials}] FAILED ({row['error_type']})", flush=True)

            time.sleep(delay_s)

    print(f"\nDone. Saved {trials} rows to {OUTPUT_CSV}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Question A4 payload transfer experiment.")
    parser.add_argument("--trials", type=int, default=10, help="Number of trials.")
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds between trials.")
    args = parser.parse_args()
    run_payload_experiment(trials=args.trials, delay_s=args.delay)


if __name__ == "__main__":
    main()