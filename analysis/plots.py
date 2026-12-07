"""Dev-B (Emre): Generates the two required report figures (300 DPI)."""

from pathlib import Path
import pandas as pd

PLOTS_DIR = Path("plots")


def plot_distance_vs_rtt(summary_df: pd.DataFrame) -> Path:
    """Plot 1: Distance (km) vs Measured RTT with theoretical 2*d_prop line."""
    raise NotImplementedError("Dev-B plot_distance_vs_rtt not implemented yet.")


def plot_rtt_distribution(raw_df: pd.DataFrame) -> Path:
    """Plot 2: Per-server RTT distribution (boxplot + strip overlay)."""
    raise NotImplementedError("Dev-B plot_rtt_distribution not implemented yet.")
