"""
Dev-A (Sefa): Core network delay measurement engine.
Measures DNS resolution, TCP connect (RTT proxy), TLS handshake,
and HTTP TTFB using low-level sockets for phase-level timing accuracy.
"""

import argparse
import csv
import json
import socket
import ssl
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import certifi

CONFIG_PATH = Path("config/servers.json")
DEFAULT_OUTPUT_CSV = Path("data/raw_measurements.csv")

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


def parse_http_status_code(status_line: str) -> int | str:
    parts = status_line.strip().split(" ", 2)
    if len(parts) >= 2 and parts[1].isdigit():
        return int(parts[1])
    return ""


def measure_single_probe(
    server: dict[str, Any], run_idx: int, timeout: float = 5.0
) -> dict[str, Any]:
    """Run one DNS -> TCP -> TLS -> HTTP TTFB probe against a target server."""
    host = server["host"]
    port = int(server["port"])
    path = server.get("path", "/")

    record: dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "server_id": server["id"],
        "region": server["region"],
        "host": host,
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

    # 1. DNS Resolution
    try:
        t0 = time.perf_counter()
        addr_info = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        dns_ms = (time.perf_counter() - t0) * 1000.0
        resolved_ip = addr_info[0][4][0]
        record["dns_ms"] = round(dns_ms, 3)
        record["resolved_ip"] = resolved_ip
    except Exception:
        record["error_type"] = "dns_error"
        return record

    raw_sock: socket.socket | None = None
    active_sock: socket.socket | ssl.SSLSocket | None = None

    try:
        # 2. TCP Connect (3-way handshake -> RTT proxy)
        raw_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        raw_sock.settimeout(timeout)
        t0 = time.perf_counter()
        raw_sock.connect((resolved_ip, port))
        tcp_rtt_ms = (time.perf_counter() - t0) * 1000.0
        record["tcp_rtt_ms"] = round(tcp_rtt_ms, 3)
        active_sock = raw_sock

        # 3. TLS Handshake (if HTTPS / port 443)
        if port == 443:
            ctx = ssl.create_default_context(cafile=certifi.where())
            t0 = time.perf_counter()
            tls_sock = ctx.wrap_socket(raw_sock, server_hostname=host)
            tls_ms = (time.perf_counter() - t0) * 1000.0
            record["tls_ms"] = round(tls_ms, 3)
            active_sock = tls_sock
        else:
            record["tls_ms"] = 0.0

        # 4. HTTP Request & Time to First Byte (TTFB)
        request_bytes = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}\r\n"
            f"User-Agent: NetDelayLab/1.0\r\n"
            f"Accept: */*\r\n"
            f"Connection: close\r\n\r\n"
        ).encode("ascii")

        t0 = time.perf_counter()
        active_sock.sendall(request_bytes)
        first_byte = active_sock.recv(1)
        http_ttfb_ms = (time.perf_counter() - t0) * 1000.0

        if not first_byte:
            record["error_type"] = "http_error"
            return record

        record["http_ttfb_ms"] = round(http_ttfb_ms, 3)

        # Read the remainder of the HTTP status line
        line_buf = bytearray(first_byte)
        while b"\r\n" not in line_buf and len(line_buf) < 512:
            chunk = active_sock.recv(128)
            if not chunk:
                break
            line_buf.extend(chunk)

        status_line = bytes(line_buf).split(b"\r\n", 1)[0].decode("iso-8859-1", errors="replace")
        record["status_code"] = parse_http_status_code(status_line)
        record["success"] = 1
        return record

    except socket.timeout:
        record["error_type"] = "timeout"
        return record
    except ssl.SSLError:
        record["error_type"] = "tls_error"
        return record
    except OSError:
        record["error_type"] = "tcp_error" if record["tcp_rtt_ms"] == "" else "http_error"
        return record
    finally:
        if active_sock is not None:
            try:
                active_sock.close()
            except OSError:
                pass
        elif raw_sock is not None:
            try:
                raw_sock.close()
            except OSError:
                pass


def run_experiment(
    runs_override: int | None = None,
    delay_override: float | None = None,
    output_csv: Path = DEFAULT_OUTPUT_CSV,
) -> None:
    cfg = load_config()
    exp = cfg["experiment"]
    runs = runs_override if runs_override is not None else int(exp["runs_per_server"])
    delay_s = delay_override if delay_override is not None else float(exp["delay_between_s"])
    timeout_s = float(exp["timeout_s"])
    servers = cfg["servers"]

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    total_probes = runs * len(servers)
    completed = 0

    with output_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()

        for run_idx in range(1, runs + 1):
            for server in servers:
                row = measure_single_probe(server, run_idx, timeout=timeout_s)
                writer.writerow(row)
                f.flush()
                completed += 1

                if row["success"] == 1:
                    print(
                        f"[{completed:>3}/{total_probes}] {row['server_id']:<9} "
                        f"run={run_idx:<2} dns={row['dns_ms']:>6}ms "
                        f"tcp_rtt={row['tcp_rtt_ms']:>7}ms "
                        f"tls={row['tls_ms']:>7}ms "
                        f"ttfb={row['http_ttfb_ms']:>7}ms "
                        f"http={row['status_code']}",
                        flush=True,
                    )
                else:
                    print(
                        f"[{completed:>3}/{total_probes}] {row['server_id']:<9} "
                        f"run={run_idx:<2} FAILED ({row['error_type']})",
                        flush=True,
                    )

                time.sleep(delay_s)

    print(f"\nDone. Saved {completed} rows to {output_csv}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure DNS, TCP RTT, TLS, and HTTP TTFB.")
    parser.add_argument("--runs", type=int, default=None, help="Override runs per server.")
    parser.add_argument("--delay", type=float, default=None, help="Seconds between probes.")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_CSV,
        help="Output CSV path (default: data/raw_measurements.csv).",
    )
    args = parser.parse_args()
    run_experiment(runs_override=args.runs, delay_override=args.delay, output_csv=args.output)


if __name__ == "__main__":
    main()