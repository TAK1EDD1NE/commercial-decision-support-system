#!/usr/bin/env bash
# First-run deployment for a fresh server.
#
# Starts the cron scheduler and triggers the guarded one-time extraction +
# pipeline. The pull covers only completed months (rows < the 1st of the current
# month), so on a fresh server it backfills the whole history up to last month.
# On success it stamps outputs/.last_extract, so the nightly guard won't re-run
# until the next month rolls over — exactly one run.
#
# Prereqs on the server:
#   - docker + the docker compose plugin
#   - the scheduler image present locally (docker load a bundle, or
#     `docker compose build pipeline scheduler` on the server)
#   - a .env with ORACLE_* vars reachable from THIS server
#
# Optional: pass IMAGE_BUNDLE=/path/to/gica-images.tar.gz to docker load it.
set -euo pipefail
cd "$(dirname "$0")/.."

# 1) Optional: load a docker image bundle copied to the server.
if [[ -n "${IMAGE_BUNDLE:-}" ]]; then
  [[ -f "$IMAGE_BUNDLE" ]] || { echo "ERROR: IMAGE_BUNDLE=$IMAGE_BUNDLE not found" >&2; exit 1; }
  echo "Loading images from $IMAGE_BUNDLE ..."
  docker load -i "$IMAGE_BUNDLE"
fi

# 2) Bind-mount directories (Docker would otherwise create them root-owned).
mkdir -p data outputs models_saved feature_store logs

# 3) Oracle credentials must exist and be reachable from THIS server.
[[ -f .env ]] || { echo "ERROR: .env missing. cp .env.example .env and set ORACLE_*." >&2; exit 1; }
grep -q "^ORACLE_HOST=" .env || { echo "ERROR: .env is missing ORACLE_HOST." >&2; exit 1; }

# 4) Start the cron scheduler only (skip the one-shot trainer so we backfill first).
echo "Starting scheduler (cron daemon) ..."
docker compose up -d --no-deps scheduler

# 5) One-time guarded run: extract (up to the 1st of this month) + train + marker.
echo "Running guarded one-time extract + pipeline (--force) ..."
docker exec gica-ml-scheduler python /app/scripts/monthly_job.py --force

echo ""
echo "First run done. outputs/.last_extract stamped; the nightly 02:30 guard"
echo "will now skip until the next month."
echo ""
echo "To verify the pull:  docker logs gica-ml-scheduler"
echo "Scheduled log:       cat logs/monthly.log"
echo "Optional dashboard:  docker compose up -d dashboard --build"
