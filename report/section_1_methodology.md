## 1. Methodology

### 1.1 Measurement Architecture

High-level HTTP libraries aggregate connection stages into a single latency figure, making it impossible to separate individual Unit 1 delay components. To obtain phase-level granularity, we implemented a custom Python measurement engine (`collector/measure.py`) built directly on the standard `socket` and `ssl` libraries using monotonic high-resolution timers (`time.perf_counter()`).

Each probe executes four sequential, isolated phases over a fresh IPv4 TCP connection (`Connection: close`) to prevent socket reuse from hiding handshake latency:

1. **DNS Resolution (`dns_ms`):** Time taken by `socket.getaddrinfo()` to resolve the hostname to an IPv4 address.
2. **TCP Connection Setup (`tcp_rtt_ms`):** Time taken by `socket.connect()` to complete the TCP three-way handshake (`SYN` → `SYN-ACK`), which serves as our empirical Round-Trip Time (RTT) proxy.
3. **TLS Handshake (`tls_ms`):** Time taken by `ssl.SSLContext.wrap_socket()` (using the `certifi` CA bundle) to establish an encrypted session on port 443.
4. **HTTP Time to First Byte (`http_ttfb_ms`):** Elapsed time from sending a minimal `HTTP/1.1 GET` request until the first response byte arrives via `recv(1)`.

Any DNS, TCP, TLS, HTTP, or timeout failure (5.0 s threshold) is recorded with `success=0` and a categorized `error_type` so that connection reliability (`failed_connection_rate`) can be quantified alongside latency.

### 1.2 Target Selection and Non-CDN Verification

A major pitfall in geographic Internet delay studies is Anycast/CDN routing, where an overseas hostname resolves to a local edge server rather than the physical origin. Before data collection, we ran an automated verification script (`collector/verify_targets.py`) that checks both HTTP response headers and the physical lower bound of fiber propagation ($RTT_{\text{min, theory}} = 2d / s$, with $s = 2 \times 10^8\text{ m/s}$).

Two initial candidates failed this physical sanity check and were rejected:

- `www.columbia.edu` (New York, 5,760 km; theoretical min 57.6 ms) returned a 4.7 ms RTT via a local Cloudflare edge (`cf-ray`).
- `www.u-tokyo.ac.jp` (Tokyo, 10,763 km; theoretical min 107.6 ms) returned a 5.5 ms RTT from an AWS CloudFront node in Madrid (`mad56.r.cloudfront.net`).

We replaced them with verified, non-CDN academic and research-network origins spanning six geographic regions from Madrid, Spain (`40.4168° N, 3.7038° W`):

| ID          | Region         | City           | Hostname               | Resolved Origin          | Great-Circle Dist. |
| :---------- | :------------- | :------------- | :--------------------- | :----------------------- | -----------------: |
| `es_mad`    | Spain          | Madrid         | `www.rediris.es`       | RedIRIS (Spain)          |               3 km |
| `de_erl`    | Central Europe | Erlangen       | `www.fau.de`           | FAU Erlangen-Nürnberg    |           1,538 km |
| `tr_ist`    | Eastern Europe | Istanbul       | `www.itu.edu.tr`       | Istanbul Technical Univ. |           2,741 km |
| `us_mit`    | North America  | Cambridge, MA  | `mirrors.mit.edu`      | MIT Mirror               |           5,473 km |
| `jp_jaist`  | East Asia      | Nomi, Ishikawa | `ftp.jaist.ac.jp`      | JAIST Mirror             |          10,557 km |
| `au_aarnet` | Oceania        | Brisbane       | `mirror.aarnet.edu.au` | AARNet Mirror            |          17,443 km |

### 1.3 Experimental Setup and Question A4 Payload Test

All measurements were collected from a Windows laptop over a residential Wi-Fi connection in Madrid during an off-peak night window (December 7, 2026, ~02:30 CET). The main experiment ran 40 round-robin iterations across all 6 endpoints (240 total probes, 0.5 s spacing between probes to avoid rate limiting), yielding a 0.00% failure rate. Because the operating system caches DNS entries after initial lookups, DNS latency reflects cold lookups on first contact (~3–10 ms) and local OS cache hits (~0.4 ms) on subsequent rounds.

To reproduce **Question A4** (a 500 kB request and 2 kB response) without triggering `405/413` rejections on public academic web servers, we implemented a companion script (`collector/payload_test.py`) targeting a dedicated payload test endpoint (`speed.cloudflare.com`, `/__up` and `/__down`). Over 15 trials (14 successful, 1 timeout = 6.67% failure rate), we measured the baseline TCP RTT, actual 500 kB upload and 2 kB download durations on a warm HTTPS connection, and steady-state uplink/downlink throughput using 4 MiB probes to calculate the theoretical transmission delay $d_{\text{trans}} = L / R$.
