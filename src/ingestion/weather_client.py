#!/usr/bin/env python3
"""Reusable National Weather Service client (stdlib only).

Fetches the latest observation for a station and saves a deterministic
JSON snapshot under data/raw/weather/. NWS requires a User-Agent header
identifying the application; no API key is needed.

Errors are raised to the caller, never swallowed silently.
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "raw" / "weather"
DEFAULT_USER_AGENT = "CityPulse/0.1 (local learning project)"


def fetch_latest_observation(
    station_id: str = "KLGA",
    user_agent: str = DEFAULT_USER_AGENT,
    timeout: int = 30,
) -> dict:
    url = f"https://api.weather.gov/stations/{station_id}/observations/latest"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": user_agent,
            "Accept": "application/geo+json",
        },
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def snapshot_path(payload: dict, output_dir: Path) -> Path:
    props = payload.get("properties", {})
    station = props.get("stationId", "unknown")
    timestamp = props.get("timestamp", "unknown")
    safe_ts = re.sub(r"[^0-9A-Za-z]+", "-", timestamp).strip("-")
    return output_dir / f"nws_{station}_{safe_ts}.json"


def save_snapshot(payload: dict, output_dir: Path = DEFAULT_OUTPUT_DIR) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = snapshot_path(payload, output_dir)
    # Sorted keys + indent: identical payloads produce identical file bytes.
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--station", default="KLGA")
    parser.add_argument("--user-agent", default=DEFAULT_USER_AGENT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()

    payload = fetch_latest_observation(args.station, args.user_agent, args.timeout)
    path = save_snapshot(payload, args.output_dir)
    props = payload.get("properties", {})
    print(f"saved={path}")
    print(f"station={props.get('stationId')} timestamp={props.get('timestamp')}")
    print(f"temperature={props.get('temperature')}")


if __name__ == "__main__":
    main()
