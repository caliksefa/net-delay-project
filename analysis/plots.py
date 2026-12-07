"""Dev-B (Emre): Publication-quality visualizations (300 DPI)."""

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from analysis.stats_jitter import _to_bool
from analysis.theory import theoretical_min_rtt_ms


DISPLAY_LABELS = {
    "es_mad": "Madrid (ES)",
    "de_erl": "Erlangen (DE)",
    "tr_ist": "Istanbul (TR)",
    "us_mit": "MIT (US)",
    "jp_jaist": "JAIST (JP)",
    "au_aarnet": "AARNet (AU)",
}


def plot_distance_vs_rtt(
    summary_df: pd.DataFrame,
    out_path: str = "plots/distance_vs_rtt.png",
) -> None:
    plt.close("all")
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, ax = plt.subplots(figsize=(10, 6), dpi=300)

    max_dist = float(summary_df["distance_km"].max()) * 1.06
    x_line = np.linspace(0, max_dist, 300)
    y_line = [theoretical_min_rtt_ms(d) for d in x_line]

    ax.plot(
        x_line,
        y_line,
        linestyle="--",
        linewidth=2.0,
        color="#d95f02",
        label=r"Theoretical Speed-of-Light Limit ($RTT = 2 \times d / (2\times 10^8\ \mathrm{m/s})$)",
        zorder=2,
    )

    x_vals = summary_df["distance_km"].to_numpy(dtype=float)
    y_med = summary_df["rtt_median_ms"].to_numpy(dtype=float)
    y_err_low = y_med - summary_df["rtt_q1_ms"].to_numpy(dtype=float)
    y_err_high = summary_df["rtt_q3_ms"].to_numpy(dtype=float) - y_med

    ax.errorbar(
        x_vals,
        y_med,
        yerr=[y_err_low, y_err_high],
        fmt="o",
        markersize=7,
        color="#1b4965",
        ecolor="#1b4965",
        elinewidth=1.6,
        capsize=4,
        label="Measured Median TCP RTT (with IQR Q1–Q3)",
        zorder=4,
    )

    label_offsets = {
        "es_mad": (10, 10),
        "de_erl": (-42, 18),
        "tr_ist": (12, -16),
        "us_mit": (10, 10),
        "jp_jaist": (-28, 20),
        "au_aarnet": (-72, 14),
    }

    for _, row in summary_df.iterrows():
        sid = row["server_id"]
        label = DISPLAY_LABELS.get(sid, sid)
        dx, dy = label_offsets.get(sid, (6, 6))
        ax.annotate(
            f"{label}\n({row['rtt_median_ms']:.1f} ms)",
            xy=(row["distance_km"], row["rtt_median_ms"]),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=8.5,
            fontweight="medium",
            color="#102a43",
            arrowprops=dict(arrowstyle="-", color="#829ab1", lw=0.8),
        )

    ax.set_title(
        "Great-Circle Distance vs. Measured TCP RTT (Madrid Origin)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Great-Circle Distance from Madrid (km)", fontsize=10.5)
    ax.set_ylabel("Round-Trip Time — RTT (ms)", fontsize=10.5)
    ax.set_xlim(-500, max_dist)
    ax.set_ylim(0, float(summary_df["rtt_q3_ms"].max()) * 1.18)
    ax.legend(loc="upper left", frameon=True, fontsize=9.5)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_rtt_distribution(
    raw_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    out_path: str = "plots/rtt_distribution.png",
) -> None:
    plt.close("all")
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, ax = plt.subplots(figsize=(10.5, 6), dpi=300)

    raw_ok = raw_df[_to_bool(raw_df["success"])].copy()
    ordered_ids = summary_df["server_id"].tolist()

    data_per_server = [
        raw_ok[raw_ok["server_id"] == sid]["tcp_rtt_ms"].dropna().to_numpy(dtype=float)
        for sid in ordered_ids
    ]

    bp = ax.boxplot(
        data_per_server,
        positions=np.arange(1, len(ordered_ids) + 1),
        widths=0.45,
        patch_artist=True,
        showfliers=False,
        zorder=2,
    )

    for patch in bp["boxes"]:
        patch.set_facecolor("#bee9e8")
        patch.set_edgecolor("#1b4965")
        patch.set_linewidth(1.3)
    for median in bp["medians"]:
        median.set_color("#d95f02")
        median.set_linewidth(2.0)
    for whisker in bp["whiskers"]:
        whisker.set_color("#1b4965")
    for cap in bp["caps"]:
        cap.set_color("#1b4965")

    rng = np.random.default_rng(42)
    for idx, vals in enumerate(data_per_server, start=1):
        jitter_x = rng.uniform(-0.14, 0.14, size=len(vals))
        ax.scatter(
            np.full_like(vals, idx, dtype=float) + jitter_x,
            vals,
            color="#1b4965",
            alpha=0.55,
            s=22,
            edgecolors="none",
            zorder=3,
        )

        row = summary_df.iloc[idx - 1]
        y_top = float(np.max(vals))
        ax.text(
            idx,
            y_top + 7.0,
            f"J={row['jitter_avg_ms']:.1f} ms\nσ={row['rtt_std_ms']:.1f} ms",
            ha="center",
            va="bottom",
            fontsize=8,
            color="#243b53",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#f0f4f8", edgecolor="#bcccdc", lw=0.8),
        )

    x_labels = [
        f"{DISPLAY_LABELS.get(r['server_id'], r['server_id'])}\n({int(round(r['distance_km'])):,} km)"
        for _, r in summary_df.iterrows()
    ]
    ax.set_xticks(np.arange(1, len(ordered_ids) + 1))
    ax.set_xticklabels(x_labels, fontsize=9.5)

    max_y = max(float(np.max(v)) for v in data_per_server)
    ax.set_ylim(0, max_y * 1.15)
    ax.set_title(
        "TCP RTT Distribution & Jitter Across 6 Target Servers (40 Runs Each)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    ax.set_ylabel("Measured TCP RTT (ms)", fontsize=10.5)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def generate_all_plots(
    raw_csv_path: str = "data/raw_measurements.csv",
    summary_csv_path: str = "data/summary_metrics.csv",
) -> None:
    raw_df = pd.read_csv(raw_csv_path)
    summary_df = pd.read_csv(summary_csv_path)
    plot_distance_vs_rtt(summary_df)
    plot_rtt_distribution(raw_df, summary_df)


if __name__ == "__main__":
    generate_all_plots()
    print("Saved plots/distance_vs_rtt.png and plots/rtt_distribution.png")
