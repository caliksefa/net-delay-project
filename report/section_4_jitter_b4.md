## 4. Jitter & Real-Time Services (Question B4)

### 4.1 Empirical Jitter Quantification
While median RTT characterizes typical path latency, delay variation—**jitter**—captures short-term queuing and medium-access instability. We evaluate jitter using two standard metrics across the $N = 40$ consecutive rounds per target:
1. **Mean Absolute Consecutive Difference:**
   $$J_{\text{avg}} = \frac{1}{N - 1} \sum_{i=2}^{N} \left| RTT_i - RTT_{i-1} \right|$$
2. **RFC 3550 Smoothed Interarrival Jitter:**
   $$J_i = J_{i-1} + \frac{\left| RTT_i - RTT_{i-1} \right| - J_{i-1}}{16}$$

| Server ID | Distance (km) | RTT Min (ms) | RTT Median (ms) | RTT Max (ms) | Std Dev $\sigma$ (ms) | IQR (ms) | Consecutive Jitter $J_{\text{avg}}$ (ms) | RFC 3550 Jitter (ms) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `es_mad` | 2.83 | 4.55 | 23.93 | 130.48 | 20.33 | 8.74 | 17.74 | 14.85 |
| `de_erl` | 1,537.55 | 36.68 | 59.00 | 118.59 | 18.28 | 16.99 | 20.38 | 16.98 |
| `tr_ist` | 2,741.29 | 60.08 | 74.27 | 95.82 | 9.49 | 17.98 | 12.33 | 10.21 |
| `us_mit` | 5,473.24 | 110.45 | 130.15 | 162.72 | 10.88 | 9.16 | 10.78 | 10.73 |
| `jp_jaist` | 10,556.54 | 270.79 | 298.69 | 336.01 | 15.02 | 21.66 | 16.29 | 14.68 |
| `au_aarnet` | 17,443.25 | 291.08 | 312.86 | 400.94 | 18.47 | 13.53 | 18.97 | 17.05 |

*Table 4: Dispersion and jitter metrics across all six target servers.*

Crucially, jitter does **not** scale monotonically with geographic distance. The closest target, `es_mad` (`2.83 km`), exhibits the highest standard deviation ($\sigma = 20.33\ \text{ms}$) and a consecutive jitter of $J_{\text{avg}} = 17.74\ \text{ms}$, driven by sharp transient spikes up to `130.48 ms` (compared to its `4.55 ms` minimum). By contrast, the transoceanic path to `us_mit` (`5,473.24 km`) exhibits nearly half the jitter ($J_{\text{avg}} = 10.78\ \text{ms}$, $\sigma = 10.88\ \text{ms}$), demonstrating that last-mile wireless variability often outweighs backbone stability.

---

### 4.2 Question B4: Why Jitter Is More Harmful Than Constant Delay in Real-Time Services
In interactive real-time applications—such as Voice over IP (VoIP), live video conferencing, and cloud gaming—media frames are generated at fixed intervals (e.g., every `20 ms` in VoIP codecs) and must be rendered at the exact same cadence to preserve intelligible audio and smooth motion.

1. **Predictability of Constant Delay:** If a network introduces a moderate, **constant** end-to-end delay (e.g., a steady `100 ms` with $J \approx 0\ \text{ms}$), consecutive packets arrive spaced exactly `20 ms` apart. Within ITU-T G.114 conversational bounds (`< 150 ms` one-way), human participants effortlessly adapt to the fixed offset without audio distortion or visual stuttering.
2. **Playout Buffer Mechanics and Late Packet Loss:** Under high jitter (such as the `4.55 ms` to `130.48 ms` swings observed on `es_mad`, or the `400.94 ms` outlier on `au_aarnet`), packets bunch together during congestion and arrive late after queuing spikes. To reconstruct periodic playback, receivers employ a **playout (de-jitter) buffer** that holds incoming packets until a scheduled playback deadline $T_{\text{playout}}$.
3. **The Latency vs. Effective Loss Trade-Off:** Jitter forces real-time systems into an unavoidable dilemma:
   * **Small Playout Buffer $\rightarrow$ Effective Packet Loss (Late Loss):** If $T_{\text{playout}}$ is kept tight (e.g., `40 ms` on `es_mad`), packets caught in a `130.48 ms` spike arrive *after* their playback deadline has already passed. Even though the network never dropped those packets, the application must discard them as **late losses**, producing audible dropouts, robotic voice artifacts, or frozen video frames.
   * **Large Playout Buffer $\rightarrow$ Inflated End-to-End Latency:** Expanding $T_{\text{playout}}$ to absorb worst-case jitter tails forces *every* packet—even those arriving within `5–20 ms`—to wait in the buffer, artificially inflating mouth-to-ear latency and causing conversational talk-over.

Consequently, whereas constant delay merely shifts the timeline uniformly, jitter actively destroys temporal synchronization and degrades both perceptual quality and responsiveness.
