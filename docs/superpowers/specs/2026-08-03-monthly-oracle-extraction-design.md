# Monthly Oracle Extraction + Scheduled Pipeline — Design

Date: 2026-08-03
Status: Approved for implementation

## Goal

Automate the currently manual monthly cycle — run `collection1.sql` against the Oracle `VENTEPROD`
schema, export to CSV, copy into the data folder — so that the Docker ML pipeline refreshes itself
at the start of each month with no human steps.

Today the cycle is: *human runs SQL → exports CSVs → copies them → `docker compose up`*. This spec
adds the missing first step as code, and wires an always-on scheduler that runs extract + pipeline
at the end of each month.

## Confirmed decisions

| Topic | Decision |
|---|---|
| Trigger | Always-on scheduler container (Approach A — the scheduler runs the job itself, no Docker socket) |
| DB connection | Host + port + service name, via `python-oracledb` thin mode; credentials in a local `.env` |
| Extract scope | Incremental by default — only rows newer than what is already in each CSV |
| Full re-extract start | **2016-01-01** (the beginning of the data — current `factures.csv` already has rows back to 2016) |
| Schedule | Runs once per month on the 1st (data for the finished month is final). Implemented as a daily guard that fires the job only when a month is due — so a missed run self-heals. `CRON_SCHEDULE` sets the guard's cadence. |
| Failure recovery | Missed/stale runs self-heal via a nightly guard that re-triggers when a run is overdue |

## Architecture

```
┌──────────────────────────────┐        ┌──────────────────────────────┐
│  scheduler (NEW)             │        │  dashboard                   │
│  pipeline image + cron       │        │  Streamlit, :8501            │
│  nightly guard at 02:30:     │        │  reads outputs/ (ro)         │
│  runs extract+pipeline when  │        └──────────────▲───────────────┘
│  a month is due              │                       │
└──────────────┬───────────────┘                       │
               │ mounts: data (rw), outputs, models,   │ shared host folders
               │ feature_store, logs                   │
┌──────────────▼───────────────┐        ┌──────────────┴───────────────┐
│  Oracle DB (VENTEPROD)       │───────>│  ./data CSVs (append-only)   │
│  host:port/service from .env │  pulls │  + outputs + models_saved    │
└──────────────────────────────┘ new rows│ + feature_store             │
                                        └──────────────────────────────┘
```

The scheduler shares the host folders with the pipeline and dashboard containers, so the results it
writes are exactly what the dashboard reads. No database runs inside Docker; the DB is the existing
Oracle server, reached over the LAN.

## Components

### 1. Extraction module — `ml_pipeline/ml_pipeline/extraction.py` (new)

The DB layer. One well-bounded module with these pieces:

- **`connect_from_env()`** — builds an `oracledb` thin-mode connection from env vars
  (`ORACLE_HOST`, `ORACLE_PORT`, `ORACLE_SERVICE`, `ORACLE_USER`, `ORACLE_PASSWORD`).
  No Oracle Instant Client required.
- **`TABLE_SPECS`** — per-table metadata: SQL template, primary key (for dedupe), watermark date
  column, and whether the table is *incremental* (date-filtered) or *reference* (full replace).
  Mirrors `collection1.sql` exactly: 11 incremental + 6 reference = 17 tables, matching
  `config.CSV_FILES`.
- **`extract_table(conn, spec, watermark)`** — runs one parameterized query and returns a DataFrame.
- **`incremental_extract(data_dir, conn)`** — the monthly path (see algorithm below).
- **`full_extract(data_dir, conn)`** — re-extracts every table from 2016-01-01 and replaces the CSVs.
- **`append_and_dedupe(existing, new, pk)`** — concat, drop duplicates on PK keeping the latest row.
- **`write_csv(df, path, date_cols)`** — writes semicolon-delimited CSV in the loader's exact format.

SQL templates are ported from `collection1.sql`, with the date literal replaced by a `:watermark`
bind so the same template serves both incremental and full mode:

```sql
-- incremental + full share this shape
SELECT FACTURE_ID, CLIENT_ID, ..., FACT_BONUS
FROM   VENTEPROD.FACTURE
WHERE  DATE_FACTURE >= :watermark
AND    DATE_FACTURE <  TRUNC(SYSDATE) + 1;
```

Reference tables (`produits`, `ristournes_bar`, `ristournes_bar_ligne`, `nature_client`, `secterus`,
`segments`) have no date column and are extracted without a `WHERE`.

### 2. CLI — `ml_pipeline/scripts/extract_oracle.py` (new)

Thin wrapper over the module:

- `python scripts/extract_oracle.py` — incremental (default)
- `python scripts/extract_oracle.py --full` — full rebuild from 2016-01-01
- `python scripts/extract_oracle.py --dry-run` — connects and reports rows/date ranges that *would*
  be pulled, writes nothing (used to validate `.env` before the first real run)
- `--data-dir <path>` — override the data folder (default `ml_pipeline/data`)

Loads `.env` via `python-dotenv` if the `ORACLE_*` vars are not already in the environment (so it
works identically on the host and in the container, where compose injects them via `env_file`).

### 3. Entry point — `ml_pipeline/run.py` (modified)

Adds `--extract` (and `--full`, which implies `--extract`). When present, extraction runs first, then
the existing pipeline. Backwards compatible: plain `python run.py` behaves exactly as today.

### 4. Scheduler — `ml_pipeline/Dockerfile.scheduler` + compose (new)

- `Dockerfile.scheduler`: `FROM gica-ml-pipeline:latest`, `apt-get install cron`, copy a small
  entrypoint that installs the crontab and runs `cron -f` in the foreground.
- `docker-compose.yml` gains a `scheduler` service:
  - `env_file: .env` (Oracle credentials + `CRON_SCHEDULE`)
  - `restart: unless-stopped`
  - volumes: `./data:/app/data` (**rw** — the scheduler is the only writer), `./outputs`,
    `./models_saved`, `./feature_store`, `./logs:/var/log/scheduler`
- The `pipeline` service gets an explicit `image: gica-ml-pipeline:latest` tag so the scheduler image
  can build `FROM` it; it stays the manual/one-shot runner. Its `./data` mount changes from `:ro` to
  read-write so a manual `docker compose run pipeline python run.py --extract` can also write CSVs
  (harmless for the read-only train path).

### 5. Configuration — `.env`, `.env.example`, `.gitignore`

- `ml_pipeline/.env.example` (committed): documents `ORACLE_HOST`, `ORACLE_PORT`, `ORACLE_SERVICE`,
  `ORACLE_USER`, `ORACLE_PASSWORD`, `CRON_SCHEDULE` (default `30 2 * * *` — daily 02:30 guard; the
  job itself only executes when a month is due).
- `ml_pipeline/.env` (local, not committed): the real values the user fills in.
- Root `.gitignore`: add `.env` (currently missing — credentials must never be committed).
  `.dockerignore` already excludes `.env` from image builds.
- `EXTRACT_START_DATE = "2016-01-01"` lives in `config.py` (used for full mode and backfill).

## Incremental extraction algorithm

For each incremental table on a monthly run:

1. Read the existing CSV (if present). **Watermark** = max value of the table's date column,
   parsed with the loader's format (`%Y-%m-%d %H:%M:%S.%f`). Empty/missing file → watermark =
   `EXTRACT_START_DATE` (full backfill of that table).
2. Pull rows where `date_col >= watermark AND date_col < TRUNC(SYSDATE)+1`. The `>=` (inclusive)
   boundary re-pulls rows at the watermark instant; the PK dedupe makes this safe and guards against
   date-precision truncation between DB and CSV.
3. Append, dedupe on PK keeping the latest row (catches late corrections of the previous month).
4. Write the CSV back in the loader-compatible format.

Reference tables are always fully replaced (they are small and have no date column).

**CSV format contract** (must round-trip through `loader.load_csv`): `;` separator, quoted fields,
dates rendered as `YYYY-MM-DD HH:MM:SS.sss`, uppercase column names exactly as in
`collection1.sql` / `config` (the loader renames them to snake_case). Numeric values round-trip as
floats (current magnitudes have ≤3 decimals; Decimal precision is not needed).

The first automated run treats the existing CSVs as the baseline and only appends the newest month —
no destructive backfill. Because old rows are never touched, the pre-2020 rows already in the data
are preserved automatically.

## Scheduling & resilience

Rather than a bare "1st of the month" cron line, the scheduler installs **one daily cron** running a
guard script at 02:30:

> Run the job iff `today - marker_date > 27 days` **or** `marker_date.month != today.month`.

- On the 1st after any month length, the marker's month differs from the current month → runs.
- A failed run (marker not updated) retries on subsequent days because the marker is still stale.
- A container that was down for weeks re-runs on its next check and pulls every missed month
  (watermark-based extraction makes catch-up safe).
- The 02:30 time sits after any ERP midnight close-out batch. Both the date and the time are
  configurable.

The marker is `outputs/.last_extract`, written only after extract **and** the full pipeline succeed.
Failure before the marker → the next check re-runs the job. All output goes to `./logs`
(`monthly.log`, `guard.log`), visible on the host.

Manual override: `docker compose exec scheduler python /app/scripts/monthly_job.py --force`.

## Error handling

- DB unreachable or bad credentials → extraction raises, `run.py` exits non-zero, logged; the
  scheduler container keeps running; the dashboard keeps showing the last good outputs; the next
  check retries the whole job.
- Read-only `SELECT`s only — never writes to the DB.
- Connection closed in a `finally` block.
- Reference-table replacement is the only destructive write, and it is confined to small,
  regenerable tables.

## Security

- Credentials live in `ml_pipeline/.env` (gitignored, excluded from Docker builds). They are
  visible to anyone with Docker access via `docker inspect` — acceptable for this LAN deployment,
  noted as a known limitation.
- The scheduler does **not** mount the Docker socket.

## Testing

`tests/test_extraction.py` (no live DB required):

1. **Watermark detection** — max-date extraction from a CSV; empty/missing file falls back to
   `EXTRACT_START_DATE`.
2. **Append + dedupe** — overlapping rows collapse to the latest by PK.
3. **CSV round-trip** — a written file reloads through `loader.load_csv` unchanged (separator,
   quoting, date format, column names).
4. **Parity guard** — every `config.CSV_FILES` key has exactly one `TABLE_SPECS` entry, and every
   incremental template contains a `:watermark` bind (reference templates have none).
5. **Guard rule** — `is_job_due(marker, today)` with fixed dates: same-month skip, month boundary
   run (incl. February→March), stale-marker retry.

Manual validation steps (documented in the plan): fill `.env`, run
`extract_oracle.py --dry-run`, then `docker compose config` to validate the compose file.

## Out of scope (YAGNI)

- Dashboard "last run status" page (outputs timestamps already exist; can be a follow-up).
- Email/Slack failure alerts (log file + marker are sufficient for v1).
- Secrets vault integration.
- Streaming/parallel extraction (17 small-to-medium tables, sequential is fine).

## Files touched

| File | Change |
|---|---|
| `ml_pipeline/ml_pipeline/extraction.py` | new — DB layer |
| `ml_pipeline/scripts/extract_oracle.py` | new — CLI |
| `ml_pipeline/scripts/monthly_job.py` | new — guard script (cron) |
| `ml_pipeline/run.py` | modify — `--extract` / `--full` flags |
| `ml_pipeline/Dockerfile.scheduler` | new — cron image |
| `ml_pipeline/docker-compose.yml` | modify — add `scheduler`, tag `pipeline` image |
| `ml_pipeline/requirements.txt` | modify — add `python-oracledb`, `python-dotenv` |
| `ml_pipeline/.env.example` | new — documented env template |
| `ml_pipeline/ml_pipeline/config.py` | modify — `EXTRACT_START_DATE` |
| `tests/test_extraction.py` | new — unit tests |
| `.gitignore` | modify — ignore `.env` |
