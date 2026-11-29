"""ESPN fantasy league client: raw JSON straight from ESPN's fantasy API.

Calls the same endpoint the `espn-api` package uses, but keeps ESPN's raw JSON for bronze.
Runs as a Databricks job (resources/ingestion_jobs.yml); cookies come from the `nba` secret scope.
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import requests

BASE_URL = (
    "https://lm-api-reads.fantasy.espn.com/apis/v3/games/fba"
    "/seasons/{year}/segments/0/leagues/{league_id}"
)
DEFAULT_VIEWS = ("mTeam", "mRoster", "mMatchup", "mSettings")


class EspnLeagueApi:
    """Pulls my ESPN league (teams, rosters, matchups, settings) and saves it as JSON."""

    def __init__(
        self,
        league_id: int,
        year: int,
        espn_s2: str,
        swid: str,
        output_dir: str | Path = "data/raw/espn_league",
    ) -> None:
        self.url = BASE_URL.format(year=year, league_id=league_id)
        self.cookies = {"espn_s2": espn_s2, "SWID": swid}
        self.output_dir = Path(output_dir)

    def get_league(self, views: tuple[str, ...] = DEFAULT_VIEWS) -> dict:
        """The league as raw JSON. Each `view` adds a section (teams, rosters, matchups...)."""
        response = requests.get(
            self.url, params={"view": list(views)}, cookies=self.cookies, timeout=30
        )
        response.raise_for_status()
        return response.json()

    def save_raw(self, data: dict, name: str) -> Path:
        """Save raw JSON as <output_dir>/<name>_<UTC timestamp>.json."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        path = self.output_dir / f"{name}_{stamp}.json"
        path.write_text(json.dumps(data))
        return path


if __name__ == "__main__":
    # Job: --league-id <id> --year 2027 --output-dir /Volumes/<catalog>/bronze/raw/espn_league
    from databricks.sdk.runtime import dbutils  # only available on Databricks

    parser = argparse.ArgumentParser()
    parser.add_argument("--league-id", type=int, required=True)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    api = EspnLeagueApi(
        league_id=args.league_id,
        year=args.year,
        espn_s2=dbutils.secrets.get("nba", "espn_s2"),
        swid=dbutils.secrets.get("nba", "espn_swid"),
        output_dir=args.output_dir,
    )
    print(api.save_raw(api.get_league(), "league"))
