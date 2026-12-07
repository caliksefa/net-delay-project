## 3. Comparison with Theory & Question A4

### 3.1 Why Measured RTT Exceeds Theoretical Propagation Delay
In an idealized network without queuing, processing, or transmission overhead, the minimum round-trip time is bounded strictly by electromagnetic propagation speed in single-mode optical fiber ($s \approx 2 \times 10^8\ \text{m/s}$):

$$RTT_{\text{theo}} = 2 \times d_{\text{prop}} = 2 \times \frac{d}{s}$$

As illustrated in Figure 1, every empirical measurement lies substantially above the theoretical lower bound, exhibiting a median latency inflation (stretch ratio $RTT_{\text{med}} / RTT_{\text{theo}}$) between **$1.79\times$** (`au_aarnet`) and **$3.84\times$** (`de_erl`), alongside an excess baseline latency of `23.90 ms` even for the `2.83 km` local target (`es_mad`). Three physical and architectural mechanisms account for this gap:

1. **Submarine and Terrestrial Fiber Routing Indirectness:** Great-circle (Haversine) distance represents the shortest geodesic arc on Earth's surface, whereas real fiber-optic infrastructure follows terrestrial rights-of-way, coastal landing stations, and submarine cable topologies. A striking example appears between `jp_jaist` (`10,556.54 km`) and `au_aarnet` (`17,443.25 km`): although Brisbane is `6,886.71 km` farther from Madrid than Nomi—which theoretically adds `68.87 ms` of round-trip propagation—the measured median RTT increases by only `14.17 ms` (`298.69 ms` vs. `312.86 ms`). Traffic from Madrid to Japan frequently traverses transatlantic and transpacific links (via North America) rather than a direct great-circle Eurasian path, inflating `jp_jaist`'s stretch ratio to $2.83\times$.
2. **Router Processing Delay ($d_{\text{proc}}$) and Optical Regeneration:** Intercontinental paths traverse 15 to 25+ Autonomous System (AS) border and core routers. At each hop, packet header lookups, BGP/MPLS forwarding decisions, and optical-electrical-optical (OEO) signal regeneration accumulate deterministic processing overhead.
3. **Access-Link and Queueing Overhead ($d_{\text{queue}}$):** For `es_mad` (`2.83 km`), theoretical propagation is negligible (`0.028 ms`), yet the minimum observed TCP RTT is `4.55 ms` and the median reaches `23.93 ms`. This floor reflects residential Wi-Fi MAC-layer channel access, home gateway NAT traversal, and ISP edge aggregation buffers.

---

### 3.2 Question A4: Transmission vs. Propagation Delay (`500 kB` Request / `2 kB` Response)
Question A4 evaluates the interplay between serialization (transmission) delay $d_{\text{trans}} = \frac{L}{R}$ and propagation delay $d_{\text{prop}} = \frac{d}{s}$ when sending a $L_{\text{req}} = 500\ \text{kB}$ ($512,000\ \text{bytes}$) request and receiving a $L_{\text{resp}} = 2\ \text{kB}$ ($2,048\ \text{bytes}$) response:

$$T_{\text{A4, theo}} = d_{\text{trans, req}} + d_{\text{trans, resp}} + 2 \times d_{\text{prop}}$$

To ground the bandwidth parameter $R$ empirically, 15 calibrated trials were executed against `speed.cloudflare.com` (`data/payload_measurements.csv`). Fourteen trials succeeded while Trial 6 experienced a connection timeout (`6.67%` failure rate). Table 2 reports the empirical distributions across the 14 completed trials.

| Metric | Min | Median | Mean | Std Dev | P95 | Max |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline TCP RTT (ms) | 5.73 | 23.96 | 24.66 | 9.89 | 36.82 | 43.49 |
| Probe Uplink Throughput $R_{\text{up}}$ (Mbps) | 94.63 | 249.91 | 309.02 | 189.18 | 591.74 | 684.98 |
| Probe Downlink Throughput $R_{\text{dn}}$ (Mbps) | 32.06 | 278.32 | 273.49 | 155.64 | 463.76 | 478.05 |
| Theoretical $d_{\text{trans, req}}$ for 500 kB (ms) | 5.98 | 16.40 | 19.35 | 12.30 | 41.64 | 43.29 |
| Theoretical $d_{\text{trans, resp}}$ for 2 kB (ms) | 0.034 | 0.059 | 0.118 | 0.138 | 0.386 | 0.511 |
| Measured 500 kB Request Total Time (ms) | 38.01 | 50.32 | 102.26 | 85.70 | 266.62 | 294.78 |
| Measured 2 kB Response Total Time (ms) | 23.26 | 30.88 | 79.74 | 92.07 | 261.01 | 281.39 |

*Table 2: Empirical Question A4 payload benchmark results ($14/15$ successful trials; $1$ timeout = $6.67\%$ failure rate).*

#### Comparison of Measured vs. Theoretical Payload Transfer
* **Small Response Regime (`2 kB`):** At the median downlink rate of `278.32 Mbps`, the theoretical serialization time is only **$0.059\ \text{ms}$**—virtually zero. However, the measured median completion time is **`30.88 ms`** (closely matching the `23.96 ms` baseline RTT plus server HTTP processing), with wireless queueing spikes reaching `281.39 ms`. Thus, small transfers are **latency/RTT-bound**, not bandwidth-bound.
* **Large Request Regime (`500 kB`):** At the median uplink rate of `249.91 Mbps`, serializing `512,000 bytes` requires **$16.39\ \text{ms}$** theoretically. Empirically, the median request time rises to **`50.32 ms`** (mean `102.26 ms`, max `294.78 ms`). Beyond raw link serialization, transmitting `500 kB` (~350 TCP segments) requires multiple TCP congestion-window (cwnd) round trips and exposes the burst to last-mile Wi-Fi uplink contention.

#### Distance Scaling Across the Six Target Locations
Applying the measured median link rates ($R_{\text{up}} = 249.91\ \text{Mbps}$, $R_{\text{dn}} = 278.32\ \text{Mbps}$) across all six geographic distances reveals a clear regime transition from **transmission-dominated** to **propagation-dominated** delay (Table 3):

| Target Server | Distance (km) | $d_{\text{trans, req}}$ (ms) | $d_{\text{trans, resp}}$ (ms) | $2 \times d_{\text{prop}}$ (ms) | Theoretical Total $T_{\text{A4}}$ (ms) | Transmission Share (%) | Propagation Share (%) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `es_mad` (Madrid) | 2.83 | 16.390 | 0.059 | 0.028 | 16.48 | 99.83% | 0.17% |
| `de_erl` (Erlangen) | 1,537.55 | 16.390 | 0.059 | 15.375 | 31.82 | 51.69% | 48.31% |
| `tr_ist` (Istanbul) | 2,741.29 | 16.390 | 0.059 | 27.413 | 43.86 | 37.50% | 62.50% |
| `us_mit` (Cambridge) | 5,473.24 | 16.390 | 0.059 | 54.732 | 71.18 | 23.11% | 76.89% |
| `jp_jaist` (Nomi) | 10,556.54 | 16.390 | 0.059 | 105.565 | 122.01 | 13.48% | 86.52% |
| `au_aarnet` (Brisbane) | 17,443.25 | 16.390 | 0.059 | 174.432 | 190.88 | 8.62% | 91.38% |

*Table 3: Theoretical Question A4 delay decomposition across all six target distances using measured median link bandwidths.*

At metropolitan scale (`es_mad`), link serialization accounts for **`99.83%`** of theoretical delay; at medium European range (`de_erl`), transmission and propagation contribute nearly equally (`51.69%` vs. `48.31%`); and at intercontinental distances (`au_aarnet`), the speed-of-light propagation limit dominates **`91.38%`** of total delay, rendering link-speed upgrades largely ineffective for single request-response transactions.
