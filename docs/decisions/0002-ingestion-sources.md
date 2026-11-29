# 0002: Where each data source is pulled from

**Date:** 2026-11-27 (updated 2026-11-29 after retesting from Databricks)
**Status:** Accepted

## Context

There are three data sources:

1. **NBA stats** from stats.nba.com, through the `nba_api` package.
2. **The official NBA injury report**, through the `nbainjuries` package.
3. **My ESPN fantasy league**, through the `espn-api` package. It needs my `espn_s2` and `SWID` login cookies.

On Databricks Free Edition, serverless compute can only reach a short list of allowed websites, and Databricks doesn't publish that list. Some sites also block requests from cloud servers. So each source had to be tested from both my laptop and Databricks.

## What we tested

| Source | From my laptop | From a Databricks notebook |
|---|---|---|
| NBA stats (`nba_api`) | Works | **Blocked.** The connection opens, but NBA.com never answers (read timeout), even with `nba_api`'s browser headers. NBA.com is stalling cloud servers; it isn't Free Edition blocking the site. |
| NBA injury report (`nbainjuries`) | Works | **Works.** The report PDFs download, and `nbainjuries` runs on serverless (the Java it needs is available). |
| ESPN fantasy league (`espn-api`) | Not needed | **Works** |

## Decision

Each source is pulled from the place where it works, and **every source lands its raw files in the same place, in the same layout**:

- **NBA stats:** a script on my laptop pulls them, saves the raw JSON, and `uploader.py` uploads it to the Unity Catalog volume.
- **Injury report and ESPN league:** Databricks jobs pull them and write the raw JSON straight to the same volume. The ESPN job reads its cookies from the `nba` secret scope.
- **The landing path** is `/Volumes/nba_<env>/bronze/raw/<source>/<name>_<UTC timestamp>.json`, with one folder per source (e.g. `nba_stats/`, `nba_injuries/`).
- **Auto Loader** then reads every source from that volume into the bronze tables. Everything after the volume is the same no matter where the data came from.

## Why

- **The volume is the single entry point.** The pipeline doesn't need to know whether a file came from my laptop or from Databricks.
- **Run in Databricks wherever possible.** Databricks schedules and monitors the job, reads secrets from the secret scope, and doesn't depend on my laptop being on.
- **NBA stats has no cloud option.** NBA.com blocks cloud servers, so a paid workspace wouldn't help either. A paid stats API (such as BALLDONTLIE) was the alternative, and wasn't worth paying for.

## Things to know about the raw data

- **NBA stats** arrive as column headers plus rows (`resultSets` → `headers`, `rowSet`), not as one record per row. The silver layer has to turn them into rows.
- **Injury report:**
  - Player names are written "Last, First" (e.g. "Antetokounmpo, Giannis"). Matching them to NBA stats players needs name cleaning.
  - Teams that haven't filed yet appear as one row with `Reason = "NOT YET SUBMITTED"` and no player. Silver should filter these out.
  - `nbainjuries` returns the report as a JSON string, not a Python list.
- **ESPN** player IDs are different from NBA.com IDs. The silver layer needs a table that maps one to the other.

## Consequences

- **NBA stats only update when my laptop runs the script.** This needs a schedule on the laptop (e.g. Windows Task Scheduler). If the laptop is off, stats fall behind until the next run.
- **The injury report and ESPN league update on a Databricks schedule,** whether my laptop is on or not.
- **ESPN news** isn't part of this decision. We'll revisit it later.
