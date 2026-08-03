"""Scheduler guard logic for the monthly extraction job."""

from datetime import datetime
from pathlib import Path


def parse_marker(path: Path) -> datetime | None:
    """Read the last-success timestamp from the marker file, or None."""
    if not path.exists():
        return None
    try:
        return datetime.fromisoformat(path.read_text().strip())
    except (ValueError, OSError):
        return None


def is_job_due(marker: datetime | None, today: datetime) -> bool:
    """True when a monthly run is due.

    Due when there is no marker, when the marker is more than 27 days old
    (covers the shortest month), or when the marker's month differs from the
    current month (a fresh month has begun).
    """
    if marker is None:
        return True
    return (today - marker).days > 27 or marker.month != today.month