"""Dev-B (Emre): Theoretical delay formulas (Unit 1 & Question A4)."""

import math


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def theoretical_prop_delay_ms(distance_km: float, speed_m_s: float = 2e8) -> float:
    """One-way propagation delay d_prop = d / s in milliseconds."""
    return (distance_km * 1000.0 / speed_m_s) * 1000.0


def theoretical_trans_delay_ms(size_bytes: int, bandwidth_mbps: float) -> float:
    """Transmission delay d_trans = L / R in milliseconds."""
    bits = size_bytes * 8
    bps = bandwidth_mbps * 1e6
    return (bits / bps) * 1000.0
