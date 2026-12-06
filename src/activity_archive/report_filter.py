"""Shared activity selector for standalone HTML reports."""

from datetime import date
from math import isfinite
from pathlib import Path

from activity_archive.activity import RIDE_TYPES, RUN_TYPES, activity_start_local, activity_type
from activity_archive.archive import iter_activity_dicts
from activity_archive.units import meters_to_miles, safe_float

ACTIVITY_FILTERS = {
    "all": ("All Activities", None, "Activities"),
    "run": ("Run", RUN_TYPES, "Runs"),
    "walk": ("Walk", {"Walk"}, "Walks"),
    "bike": ("Bike", RIDE_TYPES, "Rides"),
    "hike": ("Hike", {"Hike"}, "Hikes"),
}

ACTIVITY_TITLE_PREFIXES = {
    "all": "Activity",
    "run": "Running",
    "walk": "Walking",
    "bike": "Cycling",
    "hike": "Hiking",
}

ACTIVITY_FILTER_CSS = """
  .activity-filter { margin-bottom: 24px; }
  .activity-filter select {
    min-height: 44px;
    padding: 0 12px;
    border: 1px solid var(--line);
    border-radius: 8px;
    background: transparent;
    color: var(--text);
    font: inherit;
    font-size: 0.875rem;
    font-weight: 600;
  }
  .activity-filter select:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }
"""

ACTIVITY_FILTER_SCRIPT = """
  const filter = document.getElementById("activity-filter");
  const panels = Array.from(document.querySelectorAll("[data-activity-view]"));
  const host = window.frameElement ? window.parent : window;
  const url = new URL(host.location.href);
  const current = url.searchParams.get("type");
  const titlePrefix = document.querySelector("[data-activity-title-prefix]");

  function show(view) {
    filter.value = view;
    if (titlePrefix) {
      titlePrefix.textContent = filter.selectedOptions[0].dataset.titlePrefix;
      document.title = titlePrefix.parentElement.textContent;
    }
    for (const panel of panels) {
      panel.hidden = panel.dataset.activityView !== view;
    }
  }

  show(panels.some((panel) => panel.dataset.activityView === current) ? current : "all");

  filter.addEventListener("change", () => {
    show(filter.value);
    if (filter.value === "all") url.searchParams.delete("type");
    else url.searchParams.set("type", filter.value);
    url.searchParams.delete("activity");
    host.history.replaceState({ ...host.history.state, reportScrollY: null }, "", url);
  });
"""


def load_distances(activities_dir: Path) -> dict[str, list[tuple[date, float]]]:
    if not activities_dir.exists():
        raise FileNotFoundError(f"Missing activities archive dir: {activities_dir}")

    distances = {view: [] for view in ACTIVITY_FILTERS}
    for activity in iter_activity_dicts(activities_dir):
        start = activity_start_local(activity)
        miles = meters_to_miles(safe_float(activity.get("distance")))
        if start is None or not isfinite(miles) or miles <= 0:
            continue

        sport = activity_type(activity)
        for view, (_, types, _) in ACTIVITY_FILTERS.items():
            if types is None or sport in types:
                distances[view].append((start.date(), miles))
    return distances


def render_activity_filter(content: dict[str, str]) -> str:
    options = []
    panels = []
    for view, (label, _, _) in ACTIVITY_FILTERS.items():
        options.append(
            f'<option value="{view}" data-title-prefix="{ACTIVITY_TITLE_PREFIXES[view]}">{label}</option>'
        )
        hidden = " hidden" if view != "all" else ""
        panels.append(f'<div data-activity-view="{view}"{hidden}>{content[view]}</div>')
    return f"""
    <div class="activity-filter">
      <select id="activity-filter" aria-label="Activity type">{''.join(options)}</select>
    </div>
    {''.join(panels)}
    """
