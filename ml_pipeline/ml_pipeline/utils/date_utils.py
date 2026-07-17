"""Date parsing utilities."""

from datetime import datetime

import pandas as pd

from ml_pipeline.config import DATE_FORMAT


def parse_date(value: object) -> datetime | None:
    """Parse a date string from the CSV format. Returns None if unparseable."""
    if pd.isna(value) or value in ("", None):
        return None
    try:
        return datetime.strptime(str(value).strip(), DATE_FORMAT)
    except (ValueError, TypeError):
        return None
