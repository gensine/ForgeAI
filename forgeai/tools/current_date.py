"""Current Date and Time tool."""

from datetime import datetime, timezone
from typing import Dict, Any


def run() -> Dict[str, Any]:
    """Get current UTC and local ISO timestamp."""
    now = datetime.now()
    return {
        "result": {
            "iso_date": now.strftime("%Y-%m-%d"),
            "iso_timestamp": now.isoformat(),
            "year": now.year,
            "month": now.month,
            "day": now.day,
            "weekday": now.strftime("%A")
        },
        "error": None
    }
