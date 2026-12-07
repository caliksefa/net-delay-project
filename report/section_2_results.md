## 2. Empirical Results

### 2.1 End-to-End Delay Breakdown Across Target Servers
To evaluate how physical distance and network path characteristics affect end-to-end latency, we executed 40 sequential measurement rounds from Madrid, Spain (`40.4168° N, 3.7038° W`) to six verified non-CDN academic servers spanning four continents (240 total measurements). All 240 probes completed without connection timeouts or HTTP errors (`0.00%` failure rate).

Table 1 summarizes the great-circle distance, theoretical propagation lower bound ($RTT_{\text{theo}} = 2 \times d_{\text{prop}}$), median protocol phase timings (DNS, TLS handshake, HTTP TTFB), TCP RTT distribution statistics, and consecutive jitter for each target.

| Server ID | Location | Distance (km) | Theo. Min RTT (ms) | DNS Med. (ms) | TCP RTT Min (ms) | TCP RTT Med. (ms) | TCP RTT Mean (ms) | TCP RTT Std (ms) | TCP RTT IQR (ms) | TCP RTT P95 (ms) | TCP RTT Max (ms) | TLS Med. (ms) | HTTP TTFB Med. (ms) | Jitter $J_{\text{avg}}$ (ms) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `es_mad` | Madrid, ES | 2.83 | 0.028 | 0.450 | 4.55 | 23.93 | 24.94 | 20.33 | 8.74 | 47.81 | 130.48 | 19.61 | 10.99 | 17.74 |
| `de_erl` | Erlangen, DE | 1,537.55 | 15.375 | 0.418 | 36.68 | 59.00 | 62.63 | 18.28 | 16.99 | 107.90 | 118.59 | 51.87 | 93.53 | 20.38 |
| `tr_ist` | Istanbul, TR | 2,741.29 | 27.413 | 0.450 | 60.08 | 74.27 | 73.64 | 9.49 | 17.98 | 86.12 | 95.82 | 64.48 | 123.62 | 12.33 |
| `us_mit` | Cambridge, US | 5,473.24 | 54.732 | 0.430 | 110.45 | 130.15 | 131.16 | 10.88 | 9.16 | 148.52 | 162.72 | 118.89 | 226.03 | 10.78 |
| `jp_jaist` | Nomi, JP | 10,556.54 | 105.565 | 0.442 | 270.79 | 298.69 | 299.25 | 15.02 | 21.66 | 318.03 | 336.01 | 579.22 | 592.52 | 16.29 |
| `au_aarnet` | Brisbane, AU | 17,443.25 | 174.432 | 0.448 | 291.08 | 312.86 | 314.05 | 18.47 | 13.53 | 339.60 | 400.94 | 299.22 | 603.56 | 18.97 |

*Table 1: Summary of empirical delay components across 6 academic targets ($N = 40$ runs per server, $0.00\%$ failure rate).*

![Great-Circle Distance vs. Measured TCP RTT](../plots/distance_vs_rtt.png)
*Figure 1: Great-circle distance from Madrid versus measured median TCP RTT (with interquartile range Q1–Q3) compared against the theoretical fiber-optic speed-of-light lower bound.*

![TCP RTT Distribution Across 6 Target Servers](../plots/rtt_distribution.png)
*Figure 2: Distribution of measured TCP RTTs across the 6 targets ordered by distance, annotated with consecutive mean absolute jitter ($J_{\text{avg}}$) and standard deviation ($\sigma$).*

### 2.2 Key Protocol-Layer Observations
1. **Cold vs. Cached DNS Resolution:** Across all six targets, median DNS lookup times remained tightly clustered between `0.418 ms` and `0.450 ms`. Inspection of per-round traces confirms that Run 1 incurred cold recursive resolution overhead (e.g., `6.592 ms` for `es_mad`), whereas Runs 2–40 were served directly from the local operating system resolver cache (`0.449 ms` median).
2. **TLS 1.3 vs. TLS 1.2 Handshake Overhead:** The TLS phase closely tracks integer multiples of the underlying TCP RTT. Modern endpoints supporting TLS 1.3 complete cryptographic negotiation in approximately one round-trip (`118.89 ms` TLS vs. `130.15 ms` TCP RTT for `us_mit`; `299.22 ms` TLS vs. `312.86 ms` TCP RTT for `au_aarnet`). Conversely, `jp_jaist` exhibits a median TLS handshake of `579.22 ms`—nearly $2\times$ its `298.69 ms` TCP RTT—characteristic of a two-round-trip TLS 1.2 handshake.
3. **Application-Layer HTTP TTFB:** HTTP Time-to-First-Byte (`http_ttfb_ms`) captures one application-level request-response round trip plus server-side request handling. Median TTFB scales from `10.99 ms` on the local Madrid target (`es_mad`) to `603.56 ms` on the transoceanic Australian mirror (`au_aarnet`).
