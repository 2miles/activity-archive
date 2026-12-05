from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# --- Archive (source of truth) ---
ARCHIVE_DIR = PROJECT_ROOT / "archive"
ACTIVITIES_DIR = ARCHIVE_DIR / "activities"
STREAMS_DIR = ARCHIVE_DIR / "streams"
INDEX_DIR = ARCHIVE_DIR / "index"

ACTIVITY_INDEX_PATH = INDEX_DIR / "activity_index.json"

# --- Generated outputs ---
DERIVED_DIR = PROJECT_ROOT / "derived"
REPORTS_DIR = DERIVED_DIR / "reports"
MAPS_DIR = DERIVED_DIR / "maps"
THUMBNAILS_DIR = DERIVED_DIR / "thumbnails"
HEATMAPS_DIR = DERIVED_DIR / "heatmaps"
ACTIVITY_DETAILS_DIR = DERIVED_DIR / "activity-details"

ACTIVITIES_CSV_PATH = DERIVED_DIR / "activities.csv"
ACTIVITY_LOG_PATH = REPORTS_DIR / "activity_log.txt"
ACTIVITY_LOG_HTML_PATH = REPORTS_DIR / "activity_log.html"
RUNS_LOG_PATH = REPORTS_DIR / "runs_log.txt"
RUNS_LOG_MD_PATH = REPORTS_DIR / "runs_log.md"
RUNS_LOG_HTML_PATH = REPORTS_DIR / "runs_log.html"
RUNNING_VOLUME_HTML_PATH = REPORTS_DIR / "running_volume.html"
PERSONAL_BESTS_HTML_PATH = REPORTS_DIR / "personal_bests.html"
ALL_ROUTES_PATH = DERIVED_DIR / "all_routes_map.html"
RUN_DISTANCE_GRID_PATH = HEATMAPS_DIR / "running_distance_grid.html"

TOKEN_PATH = PROJECT_ROOT / "token.json"
