"""Official NBA injury report client (via the nbainjuries package).

Runs as a Databricks job (resources/ingestion_jobs.yml), or locally for testing (needs Java).
Saves raw JSON to the bronze UC volume.
"""

import argparse
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from nbainjuries import injury


class NbaInjuriesApi:
    """Pulls official NBA injury report snapshots and saves them as JSON files."""

    def __init__(self, output_dir: str | Path = "data/raw/nba_injuries") -> None:
        self.output_dir = Path(output_dir)

    def get_report(self, report_time: datetime) -> list[dict]:
        """The injury report snapshot published at `report_time` (US Eastern time)."""
        data = injury.get_reportdata(report_time)
        return json.loads(data) if isinstance(data, str) else data

    def get_latest_report(self, max_steps: int = 8) -> tuple[datetime, list[dict]]:
        """The most recent report: step back from now in 15-minute slots until one exists."""
        now_et = datetime.now(ZoneInfo("America/New_York")).replace(tzinfo=None)
        slot = now_et.replace(minute=now_et.minute // 15 * 15, second=0, microsecond=0)
        for _ in range(max_steps):
            try:
                return slot, self.get_report(slot)
            except Exception as exc:
                print(f"No report at {slot:%Y-%m-%d %H:%M} ET ({exc})")
                slot -= timedelta(minutes=15)
        raise RuntimeError(f"No injury report found in the last {max_steps * 15} minutes")

    def save_raw(self, data: list[dict], name: str) -> Path:
        """Save raw JSON as <output_dir>/<name>_<UTC timestamp>.json."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        path = self.output_dir / f"{name}_{stamp}.json"
        path.write_text(json.dumps(data))
        return path


if __name__ == "__main__":
    # Job: --output-dir /Volumes/<catalog>/bronze/raw/nba_injuries
    # Local test: uv run python src/ingestion/nba_injuries_api.py
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="data/raw/nba_injuries")
    args = parser.parse_args()

    api = NbaInjuriesApi(output_dir=args.output_dir)
    report_time, report = api.get_latest_report()
    print(f"Report {report_time:%Y-%m-%d %H:%M} ET: {len(report)} rows")
    print(api.save_raw(report, "injury_report"))
