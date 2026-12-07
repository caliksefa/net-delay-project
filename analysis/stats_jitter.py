"""Dev-B (Emre): Summary statistics, failure rate, and jitter calculations."""

from pathlib import Path
import pandas as pd

RAW_CSV = Path("data/raw_measurements.csv")
SUMMARY_CSV = Path("data/summary_metrics.csv")


def compute_summary(df: pd.DataFrame) -> pd.DataFrame:
    # TODO (Dev-B):
    # Compute per-server stats: total_runs, failed_rate_pct, mean/median/std/iqr/p95,
    # jitter_mean_abs_diff = mean(|RTT_i - RTT_{i-1}|), and theoretical_min_rtt_ms comparison.
    raise NotImplementedError("Dev-B stats_jitter not implemented yet.")
