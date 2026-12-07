# Measuring Network Delay Components on the Real Internet

**Team:** Sefa Calik (`dev-a`) & Emre Aydinoglu (`dev-b`)
**Course:** Redes de Computadores — Universidad Camilo Jose Cela (Madrid)

## Overview

Empirical measurement of real-world Internet delay components 
(DNS resolution, TCP connect RTT proxy, TLS handshake,
HTTP TTFB, jitter, and failed-connection rate)
from Madrid across 6 geographic regions, compared
against Unit 1 theoretical delay models, Question A4
(500 kB request / 2 kB response), and Question B4
(jitter impact on real-time services).

## Repository Structure

- `config/servers.json` — Shared locked configuration
(origin coordinates, 6 target endpoints, experiment & A4 defaults).
- `collector/` — **Dev-A (Sefa)**: Socket-based measurement engine (`measure.py`) and A4 payload test (`payload_test.py`).
- `analysis/` — **Dev-B (Emre)**: Mock data generator (`mock_data.py`), theoretical models (`theory.py`), statistics/jitter (`stats_jitter.py`), and plotting (`plots.py`).
- `data/` — Interface folder (`raw_measurements.csv` produced by Dev-A, `summary_metrics.csv` produced by Dev-B).
- `plots/` — Output figures (`distance_vs_rtt.png`, `rtt_distribution.png`).
- `report/` — Structured report draft and section assignments.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Parallel Workflow

- **Dev-A (Sefa):** Works on `dev-a/collector`, verifies non-CDN targets, and produces `data/raw_measurements.csv`.
- **Dev-B (Emre):** Works on `dev-b/analysis`, runs `python analysis/mock_data.py` to generate contract-compliant test data, and develops analysis/plotting scripts in parallel.
