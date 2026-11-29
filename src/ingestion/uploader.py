"""Ingestion uploader for nba-intelligence. Covers nba_data_api and nba_injuries_api.

Due to the nba_data_api blocking dbx requests, we pull data locally and upload to UC Volume.
NBA injuries, espn league APIs ran as a databricks job, making this uploader just for nba_data_api.
"""

from pathlib import Path

from databricks.sdk import WorkspaceClient


class Uploader:
    """Uploads new local raw files to the UC volume."""

    def __init__(
        self, volume_path: str = "/Volumes/nba_dev/bronze/raw", profile: str = "nba"
    ) -> None:
        self.volume_path = volume_path
        self.client = WorkspaceClient(profile=profile)

    def upload_new(self, local_dir: str, source: str) -> list[str]:
        """Upload files in local_dir that aren't already in volume/source/."""
        remote_dir = f"{self.volume_path}/{source}"
        existing = {f.name for f in self.client.files.list_directory_contents(remote_dir)}
        uploaded = []
        for path in sorted(Path(local_dir).glob("*.json")):
            if path.name not in existing:
                with path.open("rb") as f:
                    self.client.files.upload(f"{remote_dir}/{path.name}", f, overwrite=False)
                uploaded.append(path.name)
        return uploaded


if __name__ == "__main__":
    # manual test, run: uv run python src/ingestion/uploader.py
    print(Uploader().upload_new("data/raw/nba_stats", "nba_stats"))
