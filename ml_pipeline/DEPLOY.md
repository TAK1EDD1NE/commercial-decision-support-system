# Deployment — fresh server first run

The scheduled Oracle collection runs as a Docker stack. This is the runbook for
a **first deployment on a new server**. It assumes a Linux server with Docker
and the compose plugin.

## 1. Get the code + images to the server

Pick one:

**A. Transfer prebuilt images** (no build deps needed on the server):

```bash
# On your local machine
docker save gica-ml-pipeline:latest gica-ml-scheduler:latest \
  | gzip > gica-images.tar.gz
scp gica-images.tar.gz user@server:/root/

# On the server
docker load -i /root/gica-images.tar.gz
```

The scheduler image already embeds the full pipeline, so it alone is enough for
the scheduled extraction. The dashboard image (`ml_pipeline-dashboard:latest`)
must be transferred or built separately if you want the viewer on day one.

**B. Build on the server** (needs internet for pip + build tools):

```bash
git clone <your-repo> && cd ml_pipeline
docker compose build pipeline scheduler
```

## 2. Configure Oracle access

```bash
cp .env.example .env
# fill in ORACLE_HOST / ORACLE_PORT / ORACLE_SERVICE / ORACLE_USER / ORACLE_PASSWORD
```

**Important:** `ORACLE_HOST` must be reachable from the server's network — it
may differ from your local value. The extraction is thin-mode Oracle TCP, so the
server needs network access to the DB on `ORACLE_PORT` (default 1521).

Do **not** copy the `data/` directory from a local machine. A fresh server
starts with an empty `data/`; the first run backfills the whole history up to
the 1st of the current month automatically.

## 3. First run

```bash
./scripts/deploy_first_run.sh            # adds IMAGE_BUNDLE=/path/to.tar.gz to also load images
```

This:
1. starts the scheduler cron container,
2. runs the guarded job once (`monthly_job.py --force`): pulls all rows from
   2016 up to the 1st of the current month, trains the pipeline, and stamps
   `outputs/.last_extract`,
3. the nightly 02:30 cron guard then skips until the next month — one run only.

## 4. Verify

```bash
docker logs gica-ml-scheduler        # install + force-run output
cat logs/monthly.log                 # cron output
ls data/ | head                      # populated CSVs
ls outputs/forecasts/                # fresh forecasts
```

Optional dashboard: `docker compose up -d dashboard --build`.

## Notes

- **Cadence**: the cron fires daily at `30 2 * * *`, but the guard only acts when
  a run is due (no marker / new month / stale marker). Failed runs retry nightly
  until they succeed — self-healing.
- **Cutoff**: every pull is bounded by `TRUNC(SYSDATE, 'MM')` — only completed
  months enter the training data, never the partial current month.
- **Credentials never leave the server**: `.env` is gitignored and stays on the
  host next to the compose file.
