# ML Pipeline — GICA Commercial Team

Revenue prediction, client segmentation, and discount recommendation for GICA cement company.

## Setup

```bash
pip install -r requirements.txt
```

## Scheduled Oracle extraction → pipeline

The system collects new VENTEPROD rows from Oracle on a schedule and re-runs the
pipeline so forecasts always build on fresh data.

### Config

Copy `.env.example` to `.env` and fill in your Oracle reader credentials
(`ORACLE_HOST` / `ORACLE_PORT` / `ORACLE_SERVICE` / `ORACLE_USER` / `ORACLE_PASSWORD`)
and the cron cadence for the daily guard (`CRON_SCHEDULE`, default `30 2 * * *`).

### Modes

- **Incremental** (default): `python run.py --extract` pulls only rows newer than
  what each CSV already has, then runs the full pipeline.
- **Full backfill**: `python run.py --full` re-extracts every table from
  `EXTRACT_START_DATE`, then runs the pipeline.

The extraction mirrors `data collection/collection1.sql`; see
`ml_pipeline/extraction.py` for the per-table specs and watermarks.

### Scheduling (Docker)

`docker compose up --build scheduler` runs a cron daemon that calls the
self-healing guard ([scripts/monthly_job.py](scripts/monthly_job.py)) every day.
The guard itself only acts when a month's run is **due** (no success marker,
a new month, or a stale marker) — so the actual extract+pipeline runs roughly
monthly, and it retries daily until it succeeds. On success it stamps
`outputs/.last_extract`, which drives the next month's due-check. Force a run
with `--force`.

```bash
docker compose build pipeline scheduler   # build pipeline first, then scheduler
docker compose up -d scheduler
```

The scheduler shares the host `./data`, `./outputs`, `./models_saved`, and
`./feature_store` bind mounts with the rest of the stack, and writes its cron
log to `./logs/monthly.log`.

## Project Structure

```
ml_pipeline/
├── ml_pipeline/          # Main package (config, preprocessing, models, extraction)
├── tests/                # Pytest test suite
├── scripts/              # Standalone scripts (incl. scheduled guard)
├── data/                 # Copied CSV data
├── feature_store/        # Generated features
└── outputs/              # Forecasts, segments, discounts, .last_extract marker
```
