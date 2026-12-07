# Measuring Network Delay Components on the Real Internet

**Authors:** Emre Aydinoglu (`dev-b`), Sefa Calik (`dev-a`)

## 1. Methodology [Dev-A]
- Measurement architecture 
(socket-level separation: DNS, TCP connect, TLS, HTTP TTFB)
- Target server list and non-CDN verification
- Test environment (Madrid, Wi-Fi, sampling cadence)

## 2. Empirical Results [Dev-B]
- Summary metrics table (`summary_metrics.csv`)
- Figure 1: Distance vs. RTT (Measured vs. Theoretical)
- Figure 2: RTT Distribution across regions

## 3. Comparison with Theory & Question A4 [Dev-A + Dev-B]
- Discrepancies between measured RTT and 2 * d_prop (routing stretch, queuing, processing)
- Question A4 scenario (500 kB request / 2 kB response)

## 4. Jitter & Real-Time Services — Question B4 [Dev-B]
- Measured jitter metrics and playout buffer implications
- Why variable delay (jitter) degrades VoIP/gaming more than constant delay

## 5. Limitations [Dev-B]
- Wi-Fi overhead, time-of-day variance, single vantage point, great-circle distance approximation
