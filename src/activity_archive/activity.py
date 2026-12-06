from __future__ import annotations

import re
from datetime import datetime
from html import escape
from typing import Any, Optional
from urllib.parse import urlencode

from activity_archive.paths import ACTIVITY_DETAILS_DIR, THUMBNAILS_DIR

ROOT_RE = re.compile(r"root='([^']+)'")

RUN_TYPES = {"Run", "TrailRun", "VirtualRun"}
RIDE_TYPES = {"Ride", "MountainBikeRide", "GravelRide", "EBikeRide", "EMountainBikeRide", "VirtualRide"}


def activity_id(activity: dict) -> str | None:
    value = str(activity.get("id", ""))
    return value if value.isascii() and value.isdecimal() else None


def activity_detail_link(id_value: str | None, label: str, *, log_filter: str | None = None) -> str:
    text = escape(label)
    if id_value is None:
        return text
    href = f"../{ACTIVITY_DETAILS_DIR.name}/{id_value}.html"
    if log_filter is not None:
        href += f"?{urlencode({'log': log_filter})}"
    return f'<a class="activity-detail-link" href="{href}" target="_top">{text}</a>'


def activity_thumbnail(id_value: str | None) -> str:
    if id_value is None or not (THUMBNAILS_DIR / f"{id_value}.png").is_file():
        return ""
    return (
        f'<img class="route-thumbnail" src="../{THUMBNAILS_DIR.name}/{id_value}.png" '
        'width="38" height="38" alt="" loading="lazy">'
    )


def is_run(activity: dict) -> bool:
    return activity_type(activity) in RUN_TYPES


# def normalize_root_string(v: Any) -> str:
#     """
#     Normalize activity type strings.

#     Examples:
#       "root='Walk'" -> "Walk"
#       "Run"         -> "Run"
#       None          -> ""
#     """
#     if v is None:
#         return ""
#     s = str(v)
#     m = ROOT_RE.search(s)
#     return m.group(1) if m else s.strip()


# def activity_type(activity: dict) -> str:
#     """
#     Prefer 'type', fall back to 'sport_type'.
#     Returns normalized string (e.g., 'Run', 'Walk').
#     """
#     t = normalize_root_string(activity.get("type"))
#     if t:
#         return t
#     return normalize_root_string(activity.get("sport_type"))


def activity_type(activity: dict) -> str:
    """
    Prefer 'type', fall back to 'sport_type'.
    Returns normalized string (e.g., 'Run', 'Walk').
    """
    t = activity.get("type")
    if isinstance(t, str) and t:
        return t

    s = activity.get("sport_type")
    if isinstance(s, str) and s:
        return s

    return ""


# def parse_isoish_datetime(dt_str: Any) -> Optional[datetime]:
#     """
#     Parse ISO-ish datetime strings.
#     Supports:
#       - 2026-01-18T13:50:17
#       - 2026-01-18 13:50:17
#       - 2026-01-18T21:50:17+00:00
#       - ...Z
#     """
#     if not isinstance(dt_str, str) or not dt_str.strip():
#         return None
#     s = dt_str.strip().replace("Z", "+00:00")
#     if "T" not in s and " " in s:
#         s = s.replace(" ", "T", 1)
#     try:
#         return datetime.fromisoformat(s)
#     except ValueError:
#         return None


def parse_iso_datetime(dt_str: Any) -> Optional[datetime]:
    """
    Parse ISO datetime strings from Strava JSON.

    Supports:
      - 2026-03-24T04:04:59Z
      - 2026-03-23T21:04:59
      - 2026-03-24T04:04:59+00:00
    """
    if not isinstance(dt_str, str) or not dt_str:
        return None

    try:
        return datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    except ValueError:
        return None


# def activity_start_local(activity: dict) -> Optional[datetime]:
#     """Prefer start_date_local, fall back to start_date."""
#     return parse_isoish_datetime(activity.get("start_date_local")) or parse_isoish_datetime(
#         activity.get("start_date")
#     )


def activity_start_local(activity: dict) -> Optional[datetime]:
    """Prefer start_date_local, fall back to start_date."""
    return parse_iso_datetime(activity.get("start_date_local")) or parse_iso_datetime(
        activity.get("start_date")
    )
