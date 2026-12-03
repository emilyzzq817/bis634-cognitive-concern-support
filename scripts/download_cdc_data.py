#!/usr/bin/env python3
"""Download a versioned CDC Cognitive Decline snapshot and dataset metadata."""

from __future__ import annotations

import argparse
import datetime as dt
import urllib.parse
import urllib.request
from pathlib import Path


DATASET_ID = "hfr9-rurv"
BASE = "https://data.cdc.gov"


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "BIS634-Cognitive-Concern-Support/1.0"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        destination.write_bytes(response.read())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--acquisition-date",
        default=dt.date.today().isoformat(),
        help="Date used in immutable snapshot filenames (YYYY-MM-DD).",
    )
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw"))
    args = parser.parse_args()

    dt.date.fromisoformat(args.acquisition_date)
    where = 'class="Cognitive Decline"'
    query = urllib.parse.urlencode({"$where": where, "$limit": 50000})

    csv_path = args.output_dir / (
        f"cdc_cognitive_decline_2015_2022_{args.acquisition_date}.csv"
    )
    metadata_path = args.output_dir / (
        f"cdc_{DATASET_ID}_metadata_{args.acquisition_date}.json"
    )

    download(f"{BASE}/resource/{DATASET_ID}.csv?{query}", csv_path)
    download(f"{BASE}/api/views/{DATASET_ID}", metadata_path)
    print(f"Downloaded {csv_path} ({csv_path.stat().st_size:,} bytes)")
    print(f"Downloaded {metadata_path} ({metadata_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()

