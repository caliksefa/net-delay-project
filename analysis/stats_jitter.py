"""Dev-B (Emre): Summary statistics, failure rate, and jitter calculations."""

import json
from pathlib import Path
import numpy as np
import pandas as pd

from analysis.theory import (
    haversine_km,
    question_a4_breakdown,
    theoretical_min_rtt_ms,
    theoretical_prop_delay_ms,
)

CONFIG_PATH = Path("config/servers.json")
RAW_CSV = Path("data/raw_measurements.csv")
PAYLOAD_CSV = Path("data/payload_measurements.csv")
SUMMARY_CSV = Path("data/summary_metrics.csv")
A4_SUMMARY_CSV = Path("data/a4_summary.csv")
A4_DIST_CSV = Path("data/a4_distance_comparison.csv")


def _to_bool(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    return series.astype(str).str.strip().str.lower().isin(["true", "1", "yes"])


def compute_consecutive_jitter_ms(rtt_values: np.ndarray) -> float:
    """Mean absolute consecutive difference: J_avg = mean(|RTT_i - RTT_{i-1}|)."""
    if len(rtt_values) < 2:
        return 0.0
    return float(np.mean(np.abs(np.diff(rtt_values))))


def compute_rfc3550_jitter_ms(rtt_values: np.ndarray) -> float:
    """RFC 3550 exponentially smoothed interarrival jitter."""
    if len(rtt_values) < 2:
        return 0.0
    jitter = 0.0
    for diff in np.abs(np.diff(rtt_values)):
        jitter += (float(diff) - jitter) / 16.0
    return jitter


def compute_summary(df: pd.DataFrame, config_path: Path = CONFIG_PATH) -> pd.DataFrame:
    cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    origin = cfg["origin"]
    speed_m_s = float(cfg.get("fiber_speed_m_per_s", 2e8))

    work_df = df.copy()
    work_df["success_bool"] = _to_bool(work_df["success"])

    rows = []
    for srv in cfg["servers"]:
        sid = srv["id"]
        dist_km = haversine_km(origin["lat"], origin["lon"], srv["lat"], srv["lon"])
        theo_prop = theoretical_prop_delay_ms(dist_km, speed_m_s)
        theo_rtt = theoretical_min_rtt_ms(dist_km, speed_m_s)

        sub_all = work_df[work_df["server_id"] == sid].sort_values("run_idx")
        total_runs = len(sub_all)
        sub_ok = sub_all[sub_all["success_bool"]].copy()
        success_runs = len(sub_ok)
        failed_rate_pct = ((total_runs - success_runs) / total_runs * 100.0) if total_runs > 0 else 0.0

        rtts = sub_ok["tcp_rtt_ms"].dropna().to_numpy(dtype=float)
        rtt_min = float(np.min(rtts))
        rtt_q1 = float(np.percentile(rtts, 25))
        rtt_median = float(np.median(rtts))
        rtt_q3 = float(np.percentile(rtts, 75))
        rtt_mean = float(np.mean(rtts))
        rtt_std = float(np.std(rtts, ddof=1)) if len(rtts) > 1 else 0.0
        rtt_iqr = rtt_q3 - rtt_q1
        rtt_p95 = float(np.percentile(rtts, 95))
        rtt_max = float(np.max(rtts))

        jitter_avg = compute_consecutive_jitter_ms(rtts)
        jitter_rfc = compute_rfc3550_jitter_ms(rtts)
        excess_delay = rtt_median - theo_rtt
        stretch_ratio = (rtt_median / theo_rtt) if theo_rtt > 0.5 else float("nan")

        rows.append(
            {
                "server_id": sid,
                "region": srv.get("region", ""),
                "city": srv.get("city", ""),
                "host": srv["host"],
                "distance_km": round(dist_km, 2),
                "theo_prop_ms": round(theo_prop, 3),
                "theo_min_rtt_ms": round(theo_rtt, 3),
                "total_runs": total_runs,
                "success_runs": success_runs,
                "failed_rate_pct": round(failed_rate_pct, 2),
                "dns_median_ms": round(float(sub_ok["dns_ms"].median()), 3),
                "tls_median_ms": round(float(sub_ok["tls_ms"].median()), 3),
                "ttfb_median_ms": round(float(sub_ok["http_ttfb_ms"].median()), 3),
                "rtt_min_ms": round(rtt_min, 3),
                "rtt_q1_ms": round(rtt_q1, 3),
                "rtt_median_ms": round(rtt_median, 3),
                "rtt_q3_ms": round(rtt_q3, 3),
                "rtt_mean_ms": round(rtt_mean, 3),
                "rtt_std_ms": round(rtt_std, 3),
                "rtt_iqr_ms": round(rtt_iqr, 3),
                "rtt_p95_ms": round(rtt_p95, 3),
                "rtt_max_ms": round(rtt_max, 3),
                "jitter_avg_ms": round(jitter_avg, 3),
                "jitter_rfc3550_ms": round(jitter_rfc, 3),
                "excess_delay_ms": round(excess_delay, 3),
                "stretch_ratio": round(stretch_ratio, 3) if not np.isnan(stretch_ratio) else "",
            }
        )

    return pd.DataFrame(rows).sort_values("distance_km").reset_index(drop=True)


def run_stats_analysis(
    config_path: Path = CONFIG_PATH,
    raw_csv_path: Path = RAW_CSV,
    payload_csv_path: Path = PAYLOAD_CSV,
    out_summary_path: Path = SUMMARY_CSV,
    out_a4_summary_path: Path = A4_SUMMARY_CSV,
    out_a4_dist_path: Path = A4_DIST_CSV,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    raw_df = pd.read_csv(raw_csv_path)
    summary_df = compute_summary(raw_df, config_path=config_path)
    Path(out_summary_path).parent.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(out_summary_path, index=False)

    cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    speed_m_s = float(cfg.get("fiber_speed_m_per_s", 2e8))
    q_a4 = cfg.get("question_a4", {"request_bytes": 512000, "response_bytes": 2048})

    a4_df = pd.read_csv(payload_csv_path)
    a4_df["success_bool"] = _to_bool(a4_df["success"])
    a4_ok = a4_df[a4_df["success_bool"]].copy()

    total_trials = len(a4_df)
    ok_trials = len(a4_ok)
    fail_pct = ((total_trials - ok_trials) / total_trials * 100.0) if total_trials > 0 else 0.0

    a4_metrics = [
        "baseline_tcp_rtt_ms",
        "req_500kb_total_ms",
        "resp_2kb_total_ms",
        "probe_uplink_mbps",
        "probe_downlink_mbps",
        "theo_d_trans_req_ms",
        "theo_d_trans_resp_ms",
    ]
    a4_rows = []
    for col in a4_metrics:
        vals = a4_ok[col].dropna()
        a4_rows.append(
            {
                "metric": col,
                "total_trials": total_trials,
                "success_trials": ok_trials,
                "failed_rate_pct": round(fail_pct, 2),
                "min": round(float(vals.min()), 3),
                "median": round(float(vals.median()), 3),
                "mean": round(float(vals.mean()), 3),
                "std": round(float(vals.std(ddof=1)), 3),
                "p95": round(float(np.percentile(vals, 95)), 3),
                "max": round(float(vals.max()), 3),
            }
        )
    a4_summary_df = pd.DataFrame(a4_rows)
    a4_summary_df.to_csv(out_a4_summary_path, index=False)

    med_up = float(a4_ok["probe_uplink_mbps"].median())
    med_dn = float(a4_ok["probe_downlink_mbps"].median())

    dist_rows = []
    for _, row in summary_df.iterrows():
        bd = question_a4_breakdown(
            distance_km=float(row["distance_km"]),
            req_bytes=int(q_a4["request_bytes"]),
            resp_bytes=int(q_a4["response_bytes"]),
            r_up_mbps=med_up,
            r_down_mbps=med_dn,
            speed_m_s=speed_m_s,
        )
        dist_rows.append(
            {
                "server_id": row["server_id"],
                "city": row["city"],
                "distance_km": row["distance_km"],
                "r_up_median_mbps": round(med_up, 2),
                "r_down_median_mbps": round(med_dn, 2),
                "d_trans_req_ms": round(bd["d_trans_req_ms"], 3),
                "d_trans_resp_ms": round(bd["d_trans_resp_ms"], 3),
                "theo_min_rtt_ms": round(bd["theo_min_rtt_ms"], 3),
                "theo_a4_total_ms": round(bd["theo_a4_total_ms"], 3),
                "trans_share_pct": round(bd["trans_share_pct"], 2),
                "prop_share_pct": round(bd["prop_share_pct"], 2),
            }
        )
    a4_dist_df = pd.DataFrame(dist_rows)
    a4_dist_df.to_csv(out_a4_dist_path, index=False)

    return summary_df, a4_summary_df, a4_dist_df


if __name__ == "__main__":
    s_df, a4_s, a4_d = run_stats_analysis()
    print(s_df.to_string(index=False))
