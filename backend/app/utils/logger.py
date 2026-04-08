"""
Logger
======
Configures structured logging that works both locally (stdout)
and on Google Cloud Run (Cloud Logging picks up stdout automatically).
"""

import logging
import sys


def setup_logging(debug: bool = False) -> None:
    """Configure root logger for structured output."""
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        stream=sys.stdout,
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # Suppress noisy third-party loggers
    logging.getLogger("googleapiclient.discovery_cache").setLevel(logging.ERROR)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
