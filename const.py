"""Constants used by the Toybox integration."""

from datetime import timedelta

DOMAIN = "toybox"

# Polling intervals
DEFAULT_SCAN_INTERVAL = timedelta(minutes=5)
ACTIVE_SCAN_INTERVAL = timedelta(seconds=30)
