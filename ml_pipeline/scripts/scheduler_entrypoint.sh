#!/bin/bash
# Scheduler container entrypoint — installs the guard cron, then runs cron in the foreground.
set -e

CRON_SCHEDULE="${CRON_SCHEDULE:-30 2 * * *}"
mkdir -p /var/log/scheduler

echo "Installing cron schedule: ${CRON_SCHEDULE}"
echo "${CRON_SCHEDULE} /usr/local/bin/python /app/scripts/monthly_job.py >> /var/log/scheduler/monthly.log 2>&1" | crontab -

exec cron -f
