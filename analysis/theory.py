"""Dev-B (Emre): Theoretical delay formulas (Unit 1 & Question A4)."""

import math


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(math.sqrt(a))


def theoretical_prop_delay_ms(distance_km: float, speed_m_s: float = 2e8) -> float:
    """One-way propagation delay d_prop = d / s in milliseconds."""
    return (distance_km * 1000.0 / speed_m_s) * 1000.0


def theoretical_min_rtt_ms(distance_km: float, speed_m_s: float = 2e8) -> float:
    """Ideal round-trip propagation delay 2 * d_prop in milliseconds."""
    return 2.0 * theoretical_prop_delay_ms(distance_km, speed_m_s)


def theoretical_trans_delay_ms(size_bytes: int, bandwidth_mbps: float) -> float:
    """Transmission delay d_trans = L / R in milliseconds."""
    if bandwidth_mbps <= 0:
        return float("nan")
    bits = size_bytes * 8.0
    bps = bandwidth_mbps * 1e6
    return (bits / bps) * 1000.0


def question_a4_breakdown(
    distance_km: float,
    req_bytes: int,
    resp_bytes: int,
    r_up_mbps: float,
    r_down_mbps: float,
    speed_m_s: float = 2e8,
) -> dict:
    """Component-wise theoretical delay breakdown for Question A4."""
    d_trans_req = theoretical_trans_delay_ms(req_bytes, r_up_mbps)
    d_trans_resp = theoretical_trans_delay_ms(resp_bytes, r_down_mbps)
    rtt_prop = theoretical_min_rtt_ms(distance_km, speed_m_s)
    total_ms = d_trans_req + d_trans_resp + rtt_prop
    return {
        "d_trans_req_ms": d_trans_req,
        "d_trans_resp_ms": d_trans_resp,
        "theo_min_rtt_ms": rtt_prop,
        "theo_a4_total_ms": total_ms,
        "trans_share_pct": ((d_trans_req + d_trans_resp) / total_ms) * 100.0 if total_ms > 0 else 0.0,
        "prop_share_pct": (rtt_prop / total_ms) * 100.0 if total_ms > 0 else 0.0,
    }


def question_a4_total_delay_ms(
    distance_km: float,
    req_bytes: int,
    resp_bytes: int,
    r_up_mbps: float,
    r_down_mbps: float,
    speed_m_s: float = 2e8,
) -> float:
    """Total theoretical Question A4 delay: d_trans(req) + d_trans(resp) + 2*d_prop."""
    return question_a4_breakdown(
        distance_km, req_bytes, resp_bytes, r_up_mbps, r_down_mbps, speed_m_s
    )["theo_a4_total_ms"]
