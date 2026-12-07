"""Dev-B (Emre): End-to-end analysis and visualization entrypoint."""

from analysis.plots import generate_all_plots
from analysis.stats_jitter import run_stats_analysis


def main() -> None:
    summary_df, a4_summary_df, a4_dist_df = run_stats_analysis()
    generate_all_plots()

    print("[OK] Generated data/summary_metrics.csv")
    print("[OK] Generated data/a4_summary.csv")
    print("[OK] Generated data/a4_distance_comparison.csv")
    print("[OK] Generated plots/distance_vs_rtt.png & plots/rtt_distribution.png\n")
    print(
        summary_df[
            [
                "server_id",
                "distance_km",
                "theo_min_rtt_ms",
                "rtt_min_ms",
                "rtt_median_ms",
                "rtt_mean_ms",
                "rtt_std_ms",
                "jitter_avg_ms",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
