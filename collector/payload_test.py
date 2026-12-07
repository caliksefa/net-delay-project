"""
Dev-A (Sefa): Question A4 reproduction (500 kB request / 2 kB response).
Measures upload/download transfer times against a test endpoint to compare
with theoretical transmission delay d_trans = L / R.
"""

from pathlib import Path

OUTPUT_PAYLOAD_CSV = Path("data/payload_measurements.csv")
REQUEST_BYTES = 500 * 1024
RESPONSE_BYTES = 2 * 1024


def run_payload_experiment(endpoint_url: str, trials: int = 10) -> None:
    # TODO (Dev-A): Implement 500 kB upload / 2 kB download timing test
    raise NotImplementedError("Dev-A payload test not implemented yet.")


if __name__ == "__main__":
    pass
