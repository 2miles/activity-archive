#!/usr/bin/env python3
"""
Generate filterable monthly activity logs from archived activity JSON.

Input:
  archive/activities/*.json

Output:
  derived/reports/activity_log.html

Newest -> oldest.
Activities are grouped by month with activity type badges, distance, and minutes.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from html import escape
from pathlib import Path

from activity_archive.activity import (
    RIDE_TYPES, activity_detail_link, activity_id, activity_start_local,
    activity_thumbnail, activity_type,
)
from activity_archive.archive import iter_activity_dicts
from activity_archive.paths import ACTIVITIES_DIR, ACTIVITY_LOG_HTML_PATH
from activity_archive.report_filter import (
    ACTIVITY_FILTER_CSS, ACTIVITY_FILTER_SCRIPT, ACTIVITY_FILTERS, render_activity_filter,
)
from activity_archive.theme import DATE_HEADING_SIZE, EMBEDDED_REPORT_SPACING_CSS, ACTIVITY_ROW_LINK_CSS, ROUTE_THUMBNAIL_CSS, THEME_CSS
from activity_archive.units import (
    meters_to_feet, meters_to_miles, mps_to_mph, pace_mmss, safe_float, safe_int,
    seconds_to_hhmmss,
)


TYPE_CLASSES = {
    "Run": "type-run",
    "TrailRun": "type-run",
    "VirtualRun": "type-run",
    "Walk": "type-walk",
    "Hike": "type-hike",
    "Ride": "type-ride",
    "VirtualRide": "type-ride",
}

TYPE_CLASSES.update(dict.fromkeys(RIDE_TYPES, "type-ride"))

LOG_COLUMNS = {
    "all": ("Type", "Miles", "Time"),
    "run": ("Miles", "Time", "Pace"),
    "walk": ("Miles", "Time", "Pace"),
    "bike": ("Miles", "Time", "Speed", "Gain"),
    "hike": ("Miles", "Time", "Gain"),
}

TYPE_LABELS = {
    "Run": ("run", "runs"),
    "TrailRun": ("trail run", "trail runs"),
    "VirtualRun": ("virtual run", "virtual runs"),
    "Walk": ("walk", "walks"),
    "Hike": ("hike", "hikes"),
    "Ride": ("ride", "rides"),
    "VirtualRide": ("virtual ride", "virtual rides"),
}


@dataclass(frozen=True)
class ActivityRow:
    date_str: str
    type_name: str
    dist_mi: float
    moving_seconds: int
    speed_mph: float | None
    gain_ft: float | None
    id_value: str | None = None


def load_activities_by_month(activities_dir: Path) -> dict[tuple[int, int], list[ActivityRow]]:
    if not activities_dir.exists():
        raise FileNotFoundError(f"Missing activities archive dir: {activities_dir}")

    by_month: dict[tuple[int, int], list[ActivityRow]] = defaultdict(list)

    for activity in iter_activity_dicts(activities_dir):
        dt_local = activity_start_local(activity)
        if dt_local is None:
            continue

        meters = safe_float(activity.get("distance"))
        moving_seconds = safe_int(activity.get("moving_time"))
        d = dt_local.date()

        by_month[(d.year, d.month)].append(
            ActivityRow(
                date_str=d.strftime("%Y-%m-%d"),
                type_name=activity_type(activity) or "Activity",
                dist_mi=meters_to_miles(meters),
                moving_seconds=moving_seconds,
                speed_mph=mps_to_mph(safe_float(activity["average_speed"])) if activity.get("average_speed") is not None else None,
                gain_ft=meters_to_feet(safe_float(activity["total_elevation_gain"])) if activity.get("total_elevation_gain") is not None else None,
                id_value=activity_id(activity),
            )
        )

    return by_month


def type_class(type_name: str) -> str:
    return TYPE_CLASSES.get(type_name, "type-other")


def type_total_label(type_name: str, count: int) -> str:
    singular, plural = TYPE_LABELS.get(
        type_name,
        (type_name.lower(), f"{type_name.lower()}s"),
    )
    return f"{count} {singular if count == 1 else plural}"


def render_type_totals(counter: Counter[str]) -> str:
    return "".join(
        f"""
          <span class="type-total {escape(type_class(type_name))}">
            {escape(type_total_label(type_name, count))}
          </span>"""
        for type_name, count in sorted(counter.items(), key=lambda item: (-item[1], item[0]))
    )


def activity_cells(row: ActivityRow, view: str) -> str:
    time = seconds_to_hhmmss(row.moving_seconds)
    cells = [f"<td>{row.dist_mi:.2f}</td>", f"<td>{time}</td>"]
    if view == "all":
        cells.insert(0, (
            f'<td class="type-column"><span class="type-badge {escape(type_class(row.type_name))}">'
            f'{escape(row.type_name)}</span></td>'
        ))
    if view in {"run", "walk"}:
        pace = pace_mmss(row.dist_mi, row.moving_seconds)
        cells.append(f"<td>{pace or '—'}</td>")
    if view == "bike":
        speed = f"{row.speed_mph:.1f} mph" if row.speed_mph is not None else "—"
        cells.append(f"<td>{speed}</td>")
    if view in {"bike", "hike"}:
        gain = f"{row.gain_ft:,.0f} ft" if row.gain_ft is not None else "—"
        cells.append(f"<td>{gain}</td>")
    return "".join(cells)


def render_activity_row(row: ActivityRow, view: str) -> str:
    started = date.fromisoformat(row.date_str)
    day = f"{started:%b} {started.day}"
    date_link = activity_detail_link(row.id_value, day, log_filter=view)
    return (
        f'<tr data-activity="{row.id_value or ""}"><td>{date_link}</td>'
        f'{activity_cells(row, view)}<td class="map-column">{activity_thumbnail(row.id_value)}</td></tr>'
    )


def render_month_section(year: int, month: int, activities: list[ActivityRow], view: str) -> str:
    month_name = date(year, month, 1).strftime("%B %Y")
    rows = sorted(activities, key=lambda row: row.date_str, reverse=True)
    total_miles = sum(row.dist_mi for row in rows)
    total_seconds = sum(row.moving_seconds for row in rows)
    count_label = ACTIVITY_FILTERS[view][2]
    stats = [
        (count_label, str(len(rows))),
        ("Distance", f"{total_miles:.2f} <span>mi</span>"),
        ("Time", seconds_to_hhmmss(total_seconds)),
    ]
    if view in {"run", "walk"}:
        pace = pace_mmss(total_miles, total_seconds)
        if pace:
            stats.append(("Average pace", f"{pace}<span>/mi</span>"))
    elif view in {"bike", "hike"} and any(row.gain_ft is not None for row in rows):
        gain = sum(row.gain_ft or 0 for row in rows)
        stats.append(("Elevation gain", f"{gain:,.0f} <span>ft</span>"))

    totals = ""
    if view == "all":
        type_counts = Counter(row.type_name for row in rows)
        totals = f'<div class="type-totals">{render_type_totals(type_counts)}</div>'
    summary = "".join(f"<div><dt>{label}</dt><dd>{value}</dd></div>" for label, value in stats)

    table_rows = "".join(render_activity_row(row, view) for row in rows)
    headers = "".join(
        '<th scope="col" class="type-column">Type</th>' if column == "Type" else f'<th scope="col">{column}</th>'
        for column in LOG_COLUMNS[view]
    )

    return f"""
    <section class="month-section">
      <div class="month-heading">
        <div class="month-title">
          <h2>{escape(month_name)}</h2>
          {totals}
        </div>
        <dl class="month-summary">{summary}</dl>
      </div>
      <div class="table-wrap">
        <table aria-label="{month_name}">
          <thead>
            <tr><th scope="col">Day</th>{headers}<th scope="col" class="map-column">Map</th></tr>
          </thead>
          <tbody>{table_rows}</tbody>
        </table>
      </div>
    </section>"""


def render_html(activities_by_month: dict[tuple[int, int], list[ActivityRow]]) -> str:
    panels = {}
    for view, (_, activity_types, _) in ACTIVITY_FILTERS.items():
        sections = []
        for (year, month), rows in sorted(activities_by_month.items(), reverse=True):
            matches = [row for row in rows if activity_types is None or row.type_name in activity_types]
            if matches:
                sections.append(render_month_section(year, month, matches, view))
        panels[view] = "".join(sections) or '<p class="empty-state">No matching activities in the archive.</p>'

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Activity Logs</title>
  <style>
{THEME_CSS}
{ACTIVITY_ROW_LINK_CSS}
  :root {{ color-scheme: dark; }}

    * {{
      box-sizing: border-box;
    }}

    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.45;
    }}

    main {{
      width: min(100%, 1180px);
      margin: 0 auto;
      padding: 28px 18px 48px;
    }}

    header {{
      margin-bottom: 36px;
    }}

    h1,
    h2 {{
      margin: 0;
    }}

    h1 {{
      font-size: clamp(3.25rem, 7vw, 5.25rem);
      font-weight: 800;
      line-height: 0.94;
      letter-spacing: -0.055em;
    }}

    h2 {{
      font-size: {DATE_HEADING_SIZE};
      font-weight: 800;
      line-height: 1;
      letter-spacing: -0.035em;
    }}

{ACTIVITY_FILTER_CSS}

    .empty-state {{ color: var(--label); }}

    h1 em {{ color: var(--accent); }}

    .month-section + .month-section {{
      margin-top: 64px;
    }}

    .month-heading {{
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 28px;
      margin-bottom: 16px;
      padding-bottom: 14px;
      border-bottom: 1px solid var(--accent);
    }}

    .month-summary {{
      display: grid;
      grid-auto-flow: column;
      grid-auto-columns: minmax(84px, auto);
      gap: 28px;
      margin: 0;
    }}

    .month-summary div {{
      min-width: 0;
    }}

    .month-summary dt {{
      margin: 0 0 2px;
      color: var(--label);
      font-size: 0.72rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.07em;
      line-height: 1.2;
    }}

    .month-summary dd {{
      margin: 0;
      color: var(--text);
      font-size: 1.05rem;
      font-weight: 700;
      letter-spacing: -0.015em;
      white-space: nowrap;
    }}

    .month-summary dd span {{
      color: var(--muted);
      font-size: 0.76em;
      font-weight: 600;
    }}

    .type-totals {{
      display: flex;
      flex-wrap: wrap;
      gap: 5px 12px;
      margin-top: 9px;
    }}

    .type-total,
    .type-badge {{
      display: inline-flex;
      color: var(--label);
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.05em;
      text-transform: uppercase;
    }}

    .type-badge {{
      min-width: 72px;
      font-size: 0.8rem;
      letter-spacing: 0.02em;
    }}

    .type-run {{
      color: var(--activity-run);
    }}

    .type-walk {{
      color: var(--activity-walk);
    }}

    .type-hike {{
      color: var(--activity-hike);
    }}

    .type-ride {{
      color: var(--activity-ride);
    }}

    .type-other {{
      color: var(--label);
    }}

    .table-wrap {{
      overflow-x: auto;
    }}

    table {{
      width: 100%;
      border-collapse: collapse;
      font-variant-numeric: tabular-nums;
    }}

    th,
    td {{
      padding: 13px 12px;
      border-bottom: 1px solid var(--line);
      text-align: right;
      white-space: nowrap;
    }}

    th:first-child,
    td:first-child,
    .type-column {{
      text-align: left;
    }}

    th {{
      color: var(--label);
      font-size: 0.72rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }}

    tr:last-child td {{
      border-bottom-color: transparent;
    }}

    @media (hover: hover) and (pointer: fine) {{
      tbody tr:hover {{
        background: var(--accent-wash);
      }}
    }}

    @media (max-width: 720px) {{
      .month-section + .month-section {{
        margin-top: 32px;
      }}

      main {{
        padding: 22px 12px 36px;
      }}

      h1 {{
        font-size: 3rem;
      }}

      .month-heading {{
        display: block;
      }}

      .month-summary {{
        grid-auto-flow: row;
        grid-template-columns: repeat(auto-fit, minmax(min(100%, 92px), 1fr));
        gap: 12px;
        margin-top: 16px;
      }}

      th, td {{
        padding: 10px 12px;
      }}
    }}

    #embedded:target > header {{ display: none; }}
{EMBEDDED_REPORT_SPACING_CSS}
{ROUTE_THUMBNAIL_CSS}
    @media (max-width: 420px) {{
      [data-activity-view="bike"] th, [data-activity-view="bike"] td {{ padding-inline: 4px; }}
      [data-activity-view="bike"] td {{ font-size: 0.875rem; }}
    }}
  </style>
</head>
<body>
  <main id="embedded">
    <header>
      <h1><span data-activity-title-prefix>Activity</span> <em>Logs</em></h1>
    </header>
    {render_activity_filter(panels)}
  </main>
<script>
{ACTIVITY_FILTER_SCRIPT}
  const restore = host.history.state?.reportScrollY;
  const activity = url.searchParams.get("activity");
  if (Number.isFinite(restore) || /^[0-9]+$/.test(activity ?? "")) {{
    window.addEventListener("load", () => window.requestAnimationFrame(() => {{
      if (Number.isFinite(restore)) {{
        window.scrollTo(0, restore);
      }} else {{
        document.querySelector(`[data-activity-view]:not([hidden]) [data-activity="${{activity}}"]`)
          ?.scrollIntoView({{ block: "center" }});
      }}
    }}));
  }}

  document.addEventListener("click", (event) => {{
    if (event.target.closest(".activity-detail-link") && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {{
      host.history.replaceState({{ ...host.history.state, reportScrollY: window.scrollY }}, "");
    }}
  }});
</script>
</body>
</html>
"""


def main() -> None:
    activities_by_month = load_activities_by_month(ACTIVITIES_DIR)
    month_count = len(activities_by_month)
    content = render_html(activities_by_month)

    ACTIVITY_LOG_HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    ACTIVITY_LOG_HTML_PATH.write_text(content, encoding="utf-8")

    print(f"Wrote {month_count} month blocks to {ACTIVITY_LOG_HTML_PATH}")


if __name__ == "__main__":
    main()
