"""Laptop runner: pull NBA stats, then upload new files to the UC volume.

Runs on my laptop only (NBA.com blocks cloud servers). Scheduled with Windows Task Scheduler.
This is noted in decisions.
Usage: uv run python src/ingestion/run_local.py [--catalog nba_dev|nba_prod]
"""

import argparse
from datetime import UTC, datetime

from nba_data_api import NbaDataApi
from uploader import Uploader


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", default="nba_dev", help="nba_dev or nba_prod")
    args = parser.parse_args()

    print(f"{datetime.now(UTC):%Y-%m-%d %H:%M:%SZ} starting run (catalog={args.catalog})")

    # 1. Pull
    api = NbaDataApi()
    path = api.save_raw(api.get_league_game_log(), "league_game_log")
    print(f"saved {path}")

    # 2. Upload anything not already in the volume
    uploader = Uploader(volume_path=f"/Volumes/{args.catalog}/bronze/raw")
    print(f"uploaded {uploader.upload_new('data/raw/nba_stats', 'nba_stats')}")


if __name__ == "__main__":
    main()
