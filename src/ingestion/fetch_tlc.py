#!/usr/bin/env python3
"""Fetch NYC TLC source files from their official publisher URLs.

Versioned source-fetch step for CityPulse: downloads raw bytes unchanged
from the publisher, verifies size/SHA-256 against known-good values from
the Bronze contracts when available, and writes a provenance manifest
(JSON) beside each downloaded file.

Run this wherever egress exists (local machine / CI). Databricks
serverless compute in this project has no external DNS egress, so the
fetched files are landed into storage (local data/raw/from_source/ now,
S3 landing at the Phase C trial) and ingested from there by Databricks.

Usage:
    .venv/bin/python src/ingestion/fetch_tlc.py --kind yellow --month 2024-01
    .venv/bin/python src/ingestion/fetch_tlc.py --kind zones
"""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "raw" / "from_source"
USER_AGENT = "CityPulse/0.1 (local learning project)"

# Known-good publisher files from data_contracts/bronze_*.yaml.
# (kind, key) -> (url, expected_size_bytes, expected_sha256)
KNOWN_FILES: dict[tuple[str, str], tuple[str, int, str]] = {
    ("yellow", "2024-01"): (
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet",
        49961641,
        "c4d59da7bbc8abaeeeb1727947ee93d9891a71acb42854bd80db1571b2030510",
    ),
    ("zones", "taxi_zone_lookup"): (
        "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv",
        12331,
        "1a99e105092230f8620f301edcca7f80d3080642ff404d28ed957d3fa222c8ed",
    ),
}


def resolve_source(kind: str, month: str) -> tuple[str, str, str, int | None, str | None]:
    """Return (url, file_name, key, expected_size, expected_sha256)."""
    if kind == "yellow":
        key = month
        file_name = f"yellow_tripdata_{month}.parquet"
        default_url = (
            "https://d37ci6vzurychx.cloudfront.net/trip-data/"
            f"yellow_tripdata_{month}.parquet"
        )
    else:
        key = "taxi_zone_lookup"
        file_name = "taxi_zone_lookup.csv"
        default_url = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"

    known = KNOWN_FILES.get((kind, key))
    if known:
        url, size, sha = known
    else:
        url, size, sha = default_url, None, None
    return url, file_name, key, size, sha


def download(url: str, dest: Path) -> tuple[int, str]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    digest = hashlib.sha256()
    written = 0
    with urllib.request.urlopen(req, timeout=120) as resp, dest.open("wb") as out:
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
            digest.update(chunk)
            written += len(chunk)
    return written, digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=["yellow", "zones"], required=True)
    parser.add_argument("--month", default="2024-01", help="Yellow trips month YYYY-MM")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    url, file_name, key, expected_size, expected_sha = resolve_source(args.kind, args.month)
    dest = args.output_dir / file_name
    fetched_at = datetime.now(timezone.utc).isoformat()

    size, sha = download(url, dest)

    size_match = None if expected_size is None else (size == expected_size)
    sha_match = None if expected_sha is None else (sha == expected_sha)
    if size_match is False or sha_match is False:
        raise SystemExit(
            f"VERIFICATION FAILED for {file_name}: size={size} (expected {expected_size}), "
            f"sha256={sha} (expected {expected_sha}). File left at {dest} for inspection; "
            "do not ingest it."
        )

    manifest = {
        "fetch_kind": args.kind,
        "key": key,
        "source_url": url,
        "fetched_at_utc": fetched_at,
        "local_path": str(dest.relative_to(PROJECT_ROOT))
        if dest.is_relative_to(PROJECT_ROOT)
        else str(dest),
        "bytes": size,
        "sha256": sha,
        "expected_bytes": expected_size,
        "expected_sha256": expected_sha,
        "size_match": size_match,
        "sha_match": sha_match,
        "fetcher": "src/ingestion/fetch_tlc.py",
    }
    manifest_path = dest.with_suffix(dest.suffix + ".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")

    print(f"file: {dest}")
    print(f"bytes: {size} size_match: {size_match}")
    print(f"sha256: {sha} sha_match: {sha_match}")
    print(f"manifest: {manifest_path}")


if __name__ == "__main__":
    main()
