#!/usr/bin/env python3
"""
Generate filterable activity distance charts from archived activity JSON.

Input:
  archive/activities/*.json

Output:
  derived/reports/running_volume.html

Daily bars show total distance by local date for the selected activity type.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from html import escape
from math import ceil, floor, log10
from pathlib import Path

from activity_archive.paths import ACTIVITIES_DIR, RUNNING_VOLUME_HTML_PATH
from activity_archive.report_filter import (
    ACTIVITY_FILTER_CSS, ACTIVITY_FILTER_SCRIPT, ACTIVITY_FILTERS, load_distances, render_activity_filter,
)
from activity_archive.theme import DATE_HEADING_SIZE, EMBEDDED_REPORT_SPACING_CSS, THEME_CSS


@dataclass(frozen=True)
class VolumeDay:
    day: date
    miles: float


@dataclass(frozen=True)
class YearActivityStats:
    count: int
    total_miles: float
    longest_miles: float

    @property
    def average_miles(self) -> float:
        return self.total_miles / self.count


def chart_x(index: int, day_width: int, left_pad: int) -> float:
    return left_pad + index * day_width + day_width / 2


def chart_y(value: float, max_value: float, top_pad: int, plot_height: int) -> float:
    if max_value <= 0:
        return top_pad + plot_height
    return top_pad + plot_height - (value / max_value) * plot_height


def linear_axis(max_value: float) -> tuple[float, list[float]]:
    """Use readable whole-mile intervals for both short runs and long rides."""
    ideal_step = max(1.0, max_value / 6)
    magnitude = 10 ** floor(log10(ideal_step))
    step = next(magnitude * factor for factor in (1, 2, 5, 10) if magnitude * factor >= ideal_step)
    intervals = max(1, ceil(max_value / step))
    return float(intervals * step), [float(index * step) for index in range(intervals + 1)]


def render_svg(
    days: list[VolumeDay],
    chart_id: str,
    axis_max: float,
    y_tick_values: list[float],
) -> str:
    day_width = 3
    left_pad = 58
    right_pad = 28
    top_pad = 28
    bottom_pad = 54
    plot_height = 360
    width = left_pad + right_pad + len(days) * day_width
    height = top_pad + plot_height + bottom_pad
    chart_bottom = top_pad + plot_height
    grid_lines = []
    for daily_value in y_tick_values:
        y = chart_y(daily_value, axis_max, top_pad, plot_height)
        grid_lines.append(
            f"""
            <g>
              <line class="grid-line" x1="{left_pad}" y1="{y:.2f}" x2="{width - right_pad}" y2="{y:.2f}" />
              <text class="axis-label" x="{left_pad - 10}" y="{y + 4:.2f}" text-anchor="end">{daily_value:.0f}</text>
            </g>"""
        )

    month_ticks = []
    seen_months: set[tuple[int, int]] = set()
    for index, volume_day in enumerate(days):
        month_key = (volume_day.day.year, volume_day.day.month)
        if month_key in seen_months:
            continue
        seen_months.add(month_key)
        x = chart_x(index, day_width, left_pad)
        month_ticks.append(
            f"""
            <g>
              <line class="month-line" x1="{x:.2f}" y1="{top_pad}" x2="{x:.2f}" y2="{chart_bottom}" />
              <text class="month-label" x="{x:.2f}" y="{height - 18}" text-anchor="middle">{escape(volume_day.day.strftime("%b"))}</text>
            </g>"""
        )

    bars = []
    for index, volume_day in enumerate(days):
        if volume_day.miles <= 0:
            continue

        x = left_pad + index * day_width - 0.5
        y = chart_y(volume_day.miles, axis_max, top_pad, plot_height)
        bar_height = max(1.0, chart_bottom - y)
        label = f"{volume_day.day.isoformat()}: {volume_day.miles:.2f} mi"
        bars.append(
            f"""
            <rect class="daily-bar" x="{x:.2f}" y="{y:.2f}" width="3" height="{bar_height:.2f}" fill="url(#bar-gradient-{chart_id})">
              <title>{escape(label)}</title>
            </rect>"""
        )

    return f"""
      <div class="chart-scroll">
        <svg class="volume-chart" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="chart-title-{chart_id} chart-desc-{chart_id}">
          <title id="chart-title-{chart_id}">Daily activity distance</title>
          <desc id="chart-desc-{chart_id}">Each bar shows the total distance recorded on that day.</desc>
          <defs>
            <linearGradient id="bar-gradient-{chart_id}" x1="0" y1="{chart_bottom}" x2="0" y2="{top_pad}" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="var(--level-1)" />
              <stop offset="28%" stop-color="var(--level-2)" />
              <stop offset="50%" stop-color="var(--level-3)" />
              <stop offset="78%" stop-color="var(--level-4)" />
              <stop offset="100%" stop-color="var(--level-5)" />
            </linearGradient>
          </defs>
          <rect class="chart-bg" x="0" y="0" width="{width}" height="{height}" rx="10" />
          {''.join(grid_lines)}
          {''.join(month_ticks)}
          <line class="axis-line" x1="{left_pad}" y1="{chart_bottom}" x2="{width - right_pad}" y2="{chart_bottom}" />
          <text class="axis-unit" x="{left_pad - 10}" y="{top_pad - 10}" text-anchor="end">mi</text>
          {''.join(bars)}
        </svg>
      </div>"""


def render_chart_panel(
    days: list[VolumeDay],
    chart_id: str,
    axis_max: float,
    y_tick_values: list[float],
    stats: YearActivityStats,
    count_label: str,
) -> str:
    start = days[0].day

    return f"""
    <section class="chart-panel">
      <div class="chart-heading">
        <h2>{escape(start.strftime("%Y"))}</h2>
        <dl class="chart-summary">
          <div><dt>Distance</dt><dd>{stats.total_miles:.1f} <span>mi</span></dd></div>
          <div><dt>{count_label}</dt><dd>{stats.count}</dd></div>
          <div><dt>Average</dt><dd>{stats.average_miles:.1f} <span>mi</span></dd></div>
          <div><dt>Longest</dt><dd>{stats.longest_miles:.1f} <span>mi</span></dd></div>
        </dl>
      </div>
      {render_svg(days, chart_id, axis_max, y_tick_values)}
    </section>"""


def render_view(view: str, distances: list[tuple[date, float]]) -> str:
    if not distances:
        return '<p class="empty-state">No matching activities with recorded distance.</p>'

    daily_miles: dict[date, float] = defaultdict(float)
    yearly_miles: dict[int, list[float]] = defaultdict(list)
    for day, miles in distances:
        daily_miles[day] += miles
        yearly_miles[day.year].append(miles)

    axis_max, y_tick_values = linear_axis(max(daily_miles.values()))
    panels = []
    for year, miles in sorted(yearly_miles.items(), reverse=True):
        start = date(year, 1, 1)
        days_in_year = (date(year, 12, 31) - start).days + 1
        dates = (start + timedelta(days=index) for index in range(days_in_year))
        days = [VolumeDay(day, daily_miles[day]) for day in dates]
        stats = YearActivityStats(len(miles), sum(miles), max(miles))
        panels.append(render_chart_panel(
            days, f"{view}-{year}", axis_max, y_tick_values, stats, ACTIVITY_FILTERS[view][2],
        ))
    return "".join(panels)


def render_html(distances_by_view: dict[str, list[tuple[date, float]]]) -> str:
    panels = {view: render_view(view, distances) for view, distances in distances_by_view.items()}
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Activity Graphs</title>
  <style>
{THEME_CSS}
{ACTIVITY_FILTER_CSS}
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

    h1 {{
      margin: 0;
      font-size: clamp(3.25rem, 7vw, 5.25rem);
      font-weight: 800;
      line-height: 0.94;
      letter-spacing: -0.055em;
    }}

    h1 em {{
      color: var(--accent);
      font-style: italic;
    }}

    .chart-panel + .chart-panel {{
      margin-top: 64px;
    }}

    .chart-heading {{
      display: flex;
      justify-content: space-between;
      gap: 28px;
      align-items: end;
      margin-bottom: 18px;
      padding-bottom: 14px;
      border-bottom: 1px solid var(--accent);
    }}

    h2 {{
      margin: 0;
      font-size: {DATE_HEADING_SIZE};
      font-weight: 800;
      line-height: 1;
      letter-spacing: -0.035em;
    }}

    .chart-summary {{
      display: grid;
      grid-auto-flow: column;
      grid-auto-columns: minmax(76px, auto);
      gap: 28px;
      margin: 0;
    }}

    .chart-summary div {{
      min-width: 0;
    }}

    .chart-summary dt {{
      margin: 0 0 2px;
      color: var(--label);
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.07em;
      line-height: 1.2;
      text-transform: uppercase;
    }}

    .chart-summary dd {{
      margin: 0;
      color: var(--text);
      font-size: 1.05rem;
      font-weight: 700;
      letter-spacing: -0.015em;
      white-space: nowrap;
    }}

    .chart-summary dd span {{
      color: var(--muted);
      font-size: 0.76em;
      font-weight: 600;
    }}

    .chart-scroll {{
      overflow-x: auto;
    }}

    .volume-chart {{
      display: block;
      width: auto;
      height: auto;
    }}

    .chart-bg {{
      fill: transparent;
    }}

    .grid-line {{
      stroke: var(--chart-grid-line);
      stroke-width: 1;
      opacity: 0.9;
    }}

    .month-line {{
      stroke: var(--chart-month-line);
      stroke-width: 1.25;
      opacity: 0.82;
    }}

    .axis-line {{
      stroke: var(--chart-axis);
      stroke-width: 1;
    }}

    .axis-label,
    .month-label {{
      fill: var(--muted);
      font-size: 12px;
    }}

    .axis-unit {{
      fill: var(--muted);
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.04em;
    }}

    .daily-bar {{
      opacity: 0.92;
      transition: filter 120ms ease, opacity 120ms ease;
    }}

    @media (hover: hover) and (pointer: fine) {{
      .daily-bar:hover {{
        filter: saturate(1.15) brightness(0.92);
        opacity: 1;
      }}
    }}

    .empty-state {{
      border: 1px solid var(--line);
      border-radius: 10px;
      background: var(--panel);
      padding: 28px;
      color: var(--muted);
    }}

    @media (max-width: 720px) {{
      .chart-panel + .chart-panel {{ margin-top: 32px; }}
    }}

    @media (max-width: 640px) {{
      main {{
        padding: 22px 12px 36px;
      }}

      h1 {{
        font-size: 3rem;
      }}

      .chart-heading {{
        display: block;
      }}

      .chart-summary {{
        grid-auto-flow: row;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 12px;
        margin-top: 16px;
      }}
    }}

    @media (max-width: 420px) {{
      .chart-summary {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px 24px;
      }}
    }}
    #embedded:target > header {{ display: none; }}
{EMBEDDED_REPORT_SPACING_CSS}
  </style>
</head>
<body>
  <main id="embedded">
    <header>
      <h1><span data-activity-title-prefix>Activity</span> <em>Graphs</em></h1>
    </header>

    {render_activity_filter(panels)}
  </main>
<script>
{ACTIVITY_FILTER_SCRIPT}
</script>
</body>
</html>
"""


def write_html(path: Path, html: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def main() -> None:
    distances = load_distances(ACTIVITIES_DIR)
    write_html(RUNNING_VOLUME_HTML_PATH, render_html(distances))
    print(f"Wrote {RUNNING_VOLUME_HTML_PATH}")


if __name__ == "__main__":
    main()
