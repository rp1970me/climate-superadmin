# FILE_BUILD: bld-20261228T0825Z-7d9e3a1b | src/config.py
import os
from datetime import timedelta, timezone, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

APP_VERSION = "0.3.0"
DEBUG_MODE = os.environ.get("DEBUG", "false").strip().lower() in ("true", "1", "yes", "on")

SUPERADMIN_HOST = os.environ.get("SUPERADMIN_HOST", "0.0.0.0").strip() or "0.0.0.0"
SUPERADMIN_PORT = int(os.environ.get("SUPERADMIN_PORT", "8101"))
SUPERADMIN_DB_PATH = os.environ.get("SUPERADMIN_DB_PATH", "/data/superadmin.db").strip() or "/data/superadmin.db"

DEFAULT_POLL_INTERVAL_SEC = max(15, int(os.environ.get("POLL_INTERVAL_SEC", "300")))
HTTP_TIMEOUT_SEC = max(2.0, float(os.environ.get("HTTP_TIMEOUT_SEC", "8.0")))
INSTANCES_JSON = os.environ.get("INSTANCES_JSON", "").strip()

TZ_NAME = os.environ.get("TZ", "Europe/Podgorica").strip() or "Europe/Podgorica"


def resolve_timezone(tz_name: str = "") -> tzinfo:
    name = str(tz_name or TZ_NAME).strip() or "Europe/Podgorica"
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, KeyError, ValueError):
        return timezone(timedelta(hours=1))


TZ = resolve_timezone(TZ_NAME)
# BUILD_END: bld-20261228T0825Z-7d9e3a1b | src/config.py | bump climate-superadmin version to 0.3.0 for Stage 2 security
