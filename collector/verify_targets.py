"""
Dev-A (Sefa): Verifies whether candidate servers in config/servers.json
are physically hosted near their stated coordinates (non-CDN check).
"""

import json
import math
import socket
import ssl
import time
from pathlib import Path

import certifi

CONFIG_PATH = Path("config/servers.json")
CDN_HEADER_SIGNATURES = (
    "cf-ray",
    "cf-cache-status",
    "x-amz-cf-id",
    "x-akamai",
    "akamai",
    "fastly",
    "x-served-by",
    "x-cdn",
)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def fetch_headers_tls(
    ip: str, host: str, port: int, path: str, verify: bool, timeout: float
) -> str:
    ctx = (
        ssl.create_default_context(cafile=certifi.where())
        if verify
        else ssl._create_unverified_context()
    )
    with socket.create_connection((ip, port), timeout=timeout) as raw_sock:
        with ctx.wrap_socket(raw_sock, server_hostname=host) as tls_sock:
            tls_sock.settimeout(timeout)
            req = (
                f"HEAD {path} HTTP/1.1\r\n"
                f"Host: {host}\r\n"
                f"User-Agent: NetDelayVerify/1.0\r\n"
                f"Connection: close\r\n\r\n"
            ).encode("ascii")
            tls_sock.sendall(req)
            buf = bytearray()
            while len(buf) < 4096:
                chunk = tls_sock.recv(1024)
                if not chunk:
                    break
                buf.extend(chunk)
                if b"\r\n\r\n" in buf:
                    break
            return bytes(buf).decode("iso-8859-1", errors="replace").lower()


def probe_target(host: str, port: int, path: str, timeout: float = 5.0) -> dict:
    ip = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]

    try:
        rdns = socket.gethostbyaddr(ip)[0]
    except OSError:
        rdns = "-"

    # Pure TCP RTT measurements (3 probes)
    rtts: list[float] = []
    for _ in range(3):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            t0 = time.perf_counter()
            sock.connect((ip, port))
            rtts.append((time.perf_counter() - t0) * 1000.0)
        finally:
            sock.close()
        time.sleep(0.2)

    # TLS + HTTP header inspection (strict first, fallback to unverified)
    ssl_note = "ssl_ok"
    headers_raw = ""
    try:
        headers_raw = fetch_headers_tls(ip, host, port, path, verify=True, timeout=timeout)
    except ssl.SSLCertVerificationError as exc:
        ssl_note = f"ssl_warn({exc.reason})"
        try:
            headers_raw = fetch_headers_tls(ip, host, port, path, verify=False, timeout=timeout)
        except Exception:
            pass
    except Exception as exc:
        ssl_note = f"hdr_err({type(exc).__name__})"

    cdn_hits = [sig for sig in CDN_HEADER_SIGNATURES if sig in headers_raw]
    return {
        "ip": ip,
        "rdns": rdns,
        "min_rtt_ms": min(rtts),
        "cdn_hits": cdn_hits,
        "ssl_note": ssl_note,
    }


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    origin = cfg["origin"]
    speed = cfg["fiber_speed_m_per_s"]

    print(
        f"{'ID':<8} {'HOST':<22} {'DIST(km)':>8} {'THEO_RTT':>9} "
        f"{'MIN_RTT':>9} {'RATIO':>6}  {'STATUS':<14} {'DETAILS'}",
        flush=True,
    )
    print("-" * 118, flush=True)

    for srv in cfg["servers"]:
        dist_km = haversine_km(origin["lat"], origin["lon"], srv["lat"], srv["lon"])
        theo_rtt = (2 * dist_km * 1000.0 / speed) * 1000.0
        try:
            res = probe_target(srv["host"], srv["port"], srv["path"])
            min_rtt = res["min_rtt_ms"]
            ratio = min_rtt / theo_rtt if theo_rtt > 0.5 else 0.0

            if dist_km > 1000 and min_rtt < theo_rtt * 0.95:
                status = "CDN_FAIL(PHYS)"
            elif dist_km > 1000 and res["cdn_hits"]:
                status = "WARN_CDN_HDR"
            else:
                status = "OK_ORIGIN"

            details = f"{res['ip']} | {res['ssl_note']} | rdns={res['rdns']}"
            if res["cdn_hits"]:
                details += f" | hdr={','.join(res['cdn_hits'])}"

            print(
                f"{srv['id']:<8} {srv['host']:<22} {dist_km:>8.0f} {theo_rtt:>8.1f}ms "
                f"{min_rtt:>8.1f}ms {ratio:>5.2f}x  {status:<14} {details}",
                flush=True,
            )
        except Exception as exc:
            print(
                f"{srv['id']:<8} {srv['host']:<22} {dist_km:>8.0f} {theo_rtt:>8.1f}ms "
                f"{'ERR':>9} {'-':>6}  {'UNREACHABLE':<14} {type(exc).__name__}: {exc}",
                flush=True,
            )


if __name__ == "__main__":
    main()