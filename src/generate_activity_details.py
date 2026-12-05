"""Build standalone activity detail pages from the local activity and stream archives."""

from html import escape
import json
from math import cos, isfinite, radians
from pathlib import Path
from tempfile import NamedTemporaryFile

from activity_archive.activity import activity_id, activity_start_local, activity_type, is_run
from activity_archive.archive import iter_activity_dicts
from activity_archive.paths import ACTIVITIES_DIR, ACTIVITY_DETAILS_DIR, MAPS_DIR, STREAMS_DIR
from activity_archive.theme import THEME_CSS
from activity_archive.units import meters_to_feet, meters_to_miles, mps_to_mph, pace_mmss, seconds_to_hhmmss
from generate_route_thumbnail import decode_points, get_encoded_polyline, normalize_points


def number(value):
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return result if isfinite(result) else None


def distance(value):
    return f"{meters_to_miles(value):,.2f} mi"


def duration(value):
    return seconds_to_hhmmss(round(value))


def elevation(value):
    return f"{meters_to_feet(value):,.0f} ft"


def speed(value):
    return f"{mps_to_mph(value):,.1f} mph"


def count(value, unit=""):
    return f"{value:,.0f}{' ' + unit if unit else ''}"


def temperature(value):
    return f"{value * 9 / 5 + 32:,.0f} °F"


SUMMARY = (
    ("Distance", "distance", distance),
    ("Moving time", "moving_time", duration),
    ("Elapsed time", "elapsed_time", duration),
    ("Elevation gain", "total_elevation_gain", elevation),
    ("Average speed", "average_speed", speed),
    ("Max speed", "max_speed", speed),
    ("Calories", "calories", lambda value: count(value, "kcal")),
)

RECORDED = (
    ("Lowest elevation", "elev_low", elevation),
    ("Highest elevation", "elev_high", elevation),
    ("Average heart rate", "average_heartrate", lambda value: count(value, "bpm")),
    ("Max heart rate", "max_heartrate", lambda value: count(value, "bpm")),
    ("Average cadence", "average_cadence", lambda value: count(value, "rpm")),
    ("Average power", "average_watts", lambda value: count(value, "W")),
    ("Weighted average power", "weighted_average_watts", lambda value: count(value, "W")),
    ("Max power", "max_watts", lambda value: count(value, "W")),
    ("Work", "kilojoules", lambda value: count(value, "kJ")),
    ("Average temperature", "average_temp", temperature),
    ("Relative effort", "suffer_score", count),
    ("Perceived exertion", "perceived_exertion", count),
)

STREAM_CHARTS = (
    ("Elevation", "altitude", meters_to_feet, "ft"),
    ("Speed", "velocity_smooth", mps_to_mph, "mph"),
    ("Heart rate", "heartrate", float, "bpm"),
    ("Cadence", "cadence", float, "rpm"),
    ("Power", "watts", float, "W"),
    ("Grade", "grade_smooth", float, "%"),
    ("Temperature", "temp", lambda value: value * 9 / 5 + 32, "°F"),
)


def format_field(record, field, formatter):
    value = number(record.get(field))
    return formatter(value) if value is not None else ""


def stat_list(title, fields):
    entries = "".join(
        f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>"
        for label, value in fields if value
    )
    return f'<section><h2>{title}</h2><dl class="stats">{entries}</dl></section>' if entries else ""


def load_streams(id_value):
    try:
        payload = json.loads((STREAMS_DIR / f"{id_value}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    streams = payload.get("streams") if isinstance(payload, dict) else None
    return streams if isinstance(streams, dict) else {}


def route_svg(activity, streams):
    coordinates = streams.get("latlng")
    points = []
    if isinstance(coordinates, list):
        for pair in coordinates:
            if isinstance(pair, (list, tuple)) and len(pair) == 2:
                lat, lon = map(number, pair)
                if lat is not None and lon is not None and abs(lat) <= 90 and abs(lon) <= 180:
                    points.append((lat, lon))
    if len(points) < 2:
        try:
            points = decode_points(get_encoded_polyline(activity))
        except (ValueError, IndexError, TypeError):
            return ""
    if any(not (-90 <= lat <= 90 and -180 <= lon <= 180) for lat, lon in points):
        return ""

    # Scale the east-west axis by latitude before fitting the trace to the canvas.
    longitude_scale = cos(radians(sum(lat for lat, _ in points) / len(points)))
    canvas = normalize_points([(lat, lon * longitude_scale) for lat, lon in points], 320, 0.08)
    step = max(1, (len(canvas) + 1499) // 1500)
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in [*canvas[:-1:step], canvas[-1]])
    markers = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" class="{style}"/>'
        for (x, y), radius, style in [(canvas[-1], 7, "route-end"), (canvas[0], 4, "route-start")]
    )
    return (
        '<svg class="route" viewBox="0 0 320 320" role="img" aria-label="Route trace">'
        f'<polyline points="{path}"/>{markers}</svg>'
    )


def route_section(activity, streams, id_value):
    map_name = f"{id_value}.png"
    if (MAPS_DIR / map_name).is_file():
        visual = f'<img class="street-map" src="../{MAPS_DIR.name}/{map_name}" alt="Street map of the activity route">'
    else:
        visual = route_svg(activity, streams)
    return f'<section><h2>Route</h2>{visual}</section>' if visual else ""


def chart_points(x_values, y_values, convert):
    points = []
    for raw_x, raw_y in zip(x_values, y_values):
        x, y = number(raw_x), number(raw_y)
        if x is not None and y is not None:
            points.append((x, convert(y)))
    return points


def stream_chart(title, field, convert, unit, streams):
    values = streams.get(field)
    if not isinstance(values, list) or len(values) < 2:
        return ""
    for axis in ("distance", "time"):
        x_values = streams.get(axis)
        if isinstance(x_values, list) and len(x_values) == len(values):
            points = chart_points(x_values, values, convert)
            if len(points) > 1 and points[-1][0] > points[0][0]:
                break
    else:
        axis = "sample"
        points = chart_points(range(len(values)), values, convert)

    if len(points) < 2:
        return ""
    x_min, x_max = min(x for x, _ in points), max(x for x, _ in points)
    y_min, y_max = min(y for _, y in points), max(y for _, y in points)
    y_range = y_max - y_min

    # Keep the low and high samples in each bucket so short peaks remain visible.
    step = max(1, (len(points) + 159) // 160)
    selected = [points[0]]
    for offset in range(0, len(points), step):
        bucket = points[offset:offset + step]
        low = min(range(len(bucket)), key=lambda index: bucket[index][1])
        high = max(range(len(bucket)), key=lambda index: bucket[index][1])
        selected.extend(bucket[index] for index in sorted({low, high}))
    selected.append(points[-1])

    coordinates = []
    for x, y in selected:
        plot_x = 8 + 344 * (x - x_min) / (x_max - x_min)
        plot_y = 82 - 74 * (y - y_min) / y_range if y_range else 45
        coordinates.append(f"{plot_x:.1f},{plot_y:.1f}")
    extent = {
        "distance": lambda: distance(x_max - x_min),
        "time": lambda: duration(x_max - x_min),
        "sample": lambda: f"{len(points):,} samples",
    }[axis]()
    return f"""<figure class="chart">
      <figcaption><strong>{title}</strong><span>{y_min:,.1f}–{y_max:,.1f} {unit}</span></figcaption>
      <svg viewBox="0 0 360 90" role="img" aria-label="{title} profile">
        <path class="chart-grid" d="M8 8h344M8 45h344M8 82h344"/>
        <polyline points="{' '.join(coordinates)}"/>
      </svg>
      <div class="chart-axis"><span>Start</span><span>{extent}</span></div>
    </figure>"""


def activity_table(title, records, name_key, columns):
    if not isinstance(records, list):
        return ""
    rows = []
    for record in records:
        if not isinstance(record, dict):
            continue
        name = escape(str(record.get(name_key) or len(rows) + 1))
        values = "".join(
            f"<td>{escape(format_field(record, field, formatter) or '—')}</td>"
            for _, field, formatter in columns
        )
        rows.append(f'<tr><th scope="row">{name}</th>{values}</tr>')
    if not rows:
        return ""
    headings = "".join(f'<th scope="col">{label}</th>' for label, _, _ in columns)
    return f"""<section><h2>{title}</h2><div class="table-wrap">
      <table aria-label="{title}"><thead><tr><th scope="col">Name</th>{headings}</tr></thead>
      <tbody>{''.join(rows)}</tbody></table>
    </div></section>"""


def render_detail(activity, streams, id_value):
    name = escape(str(activity.get("name") or "Untitled activity"))
    sport = escape(activity_type(activity) or "Activity")
    start = activity_start_local(activity)
    when = f' · <time datetime="{start.isoformat()}">{start.strftime("%b %d, %Y · %I:%M %p").replace("· 0", "· ")}</time>' if start else ""
    description = activity.get("description")
    notes = f'<p class="notes">{escape(description)}</p>' if isinstance(description, str) and description else ""
    summary = [(label, format_field(activity, field, formatter)) for label, field, formatter in SUMMARY]
    if is_run(activity):
        miles = meters_to_miles(number(activity.get("distance")) or 0)
        moving_seconds = round(number(activity.get("moving_time")) or 0)
        pace = pace_mmss(miles, moving_seconds)
        if pace:
            summary.insert(4, ("Average pace", f"{pace}/mi"))

    device = activity.get("device_name")
    power_source = activity.get("device_watts")
    recorded = [(label, format_field(activity, field, formatter)) for label, field, formatter in RECORDED]
    if isinstance(device, str):
        recorded.append(("Device", device))
    if number(activity.get("average_watts")) is not None and isinstance(power_source, bool):
        recorded.append(("Power source", "Power meter" if power_source else "Estimated"))
    flags = [label for field, label in (("commute", "Commute"), ("trainer", "Trainer"), ("manual", "Manual entry")) if activity.get(field) is True]
    if flags:
        recorded.append(("Activity tags", ", ".join(flags)))

    charts = "".join(stream_chart(*chart, streams) for chart in STREAM_CHARTS)
    profiles = f'<section><h2>Recorded streams</h2><div class="charts">{charts}</div></section>' if charts else ""
    effort_columns = (
        ("Distance", "distance", distance),
        ("Elapsed", "elapsed_time", duration),
        ("PR rank", "pr_rank", count),
    )
    # Optional columns appear only when at least one row has a value.
    split_columns = (
        ("Distance", "distance", distance),
        ("Moving", "moving_time", duration),
        ("Elevation change", "elevation_difference", elevation),
        ("Avg HR", "average_heartrate", count),
    )
    tables = []
    for label, key, name_key, columns in (
        ("Mile splits", "splits_standard", "split", split_columns),
        ("Best efforts", "best_efforts", "name", effort_columns),
        ("Segment efforts", "segment_efforts", "name", effort_columns),
    ):
        records = activity.get(key)
        if isinstance(records, list):
            available_columns = [
                column for column in columns
                if any(isinstance(row, dict) and number(row.get(column[1])) is not None for row in records)
            ]
            tables.append(activity_table(label, records, name_key, available_columns))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} · Activity Archive</title>
<style>
{THEME_CSS}
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--text); font: 1rem/1.45 Inter, system-ui, sans-serif; }}
  a {{ color: var(--accent); }}
  :focus-visible {{ outline: 2px solid var(--accent); outline-offset: 3px; }}
  .bar {{ background: var(--header-bg); }}
  .nav, main {{ width: min(100%, 1180px); margin: auto; padding-inline: 18px; }}
  .nav {{ min-height: clamp(72px, 8vw, 92px); display: flex; align-items: center; gap: 16px; }}
  .home {{
    display: grid; place-items: center; width: 44px; height: 44px; border: 1px solid var(--line);
    border-radius: 8px; color: var(--text); font-size: 1.25rem; font-weight: 800;
    line-height: 1; letter-spacing: -.06em; text-decoration: none;
  }}
  .home em {{ color: var(--accent); }}
  .log-link {{
    display: inline-flex; align-items: center; gap: 6px; min-height: 44px;
    color: var(--label); font-size: .875rem; font-weight: 650; text-decoration: none;
  }}
  .log-link:active, .log-link:focus-visible {{ color: var(--text); }}
  .log-link svg {{
    width: 16px; height: 16px; fill: none; stroke: currentColor;
    stroke-width: 1.75; stroke-linecap: round; stroke-linejoin: round;
  }}
  main {{ padding-block: 28px 48px; }}
  h1 {{ margin: 0; font-size: clamp(2.25rem, 7vw, 4.5rem); line-height: 1; letter-spacing: -.055em; overflow-wrap: anywhere; }}
  .meta {{ color: var(--label); font-size: .9rem; }}
  .notes {{ white-space: pre-wrap; overflow-wrap: anywhere; }}
  section {{ margin-top: 36px; }}
  h2 {{
    margin: 0 0 12px; padding-bottom: 8px; border-bottom: 1px solid var(--accent);
    font-size: clamp(1.5rem, 4vw, 2rem); line-height: 1.15; letter-spacing: -.03em;
  }}
  .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 140px), 1fr)); gap: 14px; margin: 0; }}
  dt {{ color: var(--label); text-transform: uppercase; letter-spacing: .06em; font-size: .72rem; font-weight: 750; }}
  dd {{ margin: 3px 0 0; font-weight: 750; overflow-wrap: anywhere; }}
  .route {{
    display: block; width: 100%; height: min(58vw, 340px); margin-bottom: 8px;
    background: var(--header-bg); border: 1px solid var(--line); border-radius: 8px;
  }}
  .route polyline, .chart polyline {{ fill: none; stroke-linecap: round; stroke-linejoin: round; }}
  .route polyline {{ stroke: var(--map-run); stroke-width: 2.5; }}
  .route-start {{ fill: var(--accent); }}
  .route-end {{ fill: var(--bg); stroke: var(--text); stroke-width: 1.5; }}
  .street-map {{
    display: block; width: auto; max-width: 100%; max-height: 440px;
    margin: 0 auto; border: 1px solid var(--line); border-radius: 8px;
  }}
  .charts {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 275px), 1fr)); gap: 16px; }}
  .chart {{ margin: 0; padding: 10px; border: 1px solid var(--line); border-radius: 8px; }}
  .chart svg {{ display: block; width: 100%; }}
  .chart polyline {{ stroke: var(--accent); stroke-width: 1.5; }}
  .chart-grid {{ fill: none; stroke: var(--line); }}
  figcaption, .chart-axis {{ display: flex; justify-content: space-between; gap: 8px; }}
  figcaption span, .chart-axis {{ color: var(--label); font-size: .78rem; }}
  .table-wrap {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }}
  th, td {{ border-bottom: 1px solid var(--line); padding: 10px 8px; text-align: right; white-space: nowrap; }}
  tr > :first-child {{ text-align: left; white-space: normal; }}
  thead th {{ color: var(--label); text-transform: uppercase; font-size: .7rem; letter-spacing: .05em; }}
  @media (hover: hover) and (pointer: fine) {{
    .log-link:hover {{ color: var(--text); }}
    tbody tr:hover {{ background: var(--accent-wash); }}
  }}
  @media (max-width: 720px) {{
    .nav, main {{ padding-inline: 12px; }}
    section {{ margin-top: 32px; }}
  }}
</style>
</head>
<body>
<header class="bar"><nav class="nav" aria-label="Activity navigation">
  <a class="home" href="/" aria-label="Back to dashboard"><span aria-hidden="true">A<em>A</em></span></a>
  <a class="log-link" href="/?report=reports%2Factivity_log.html">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19 12H5m7-7-7 7 7 7"/></svg>
    Activity Log
  </a>
</nav></header>
<main>
  <h1>{name}</h1>
  <p class="meta">{sport}{when}</p>
  {notes}
  {stat_list("Summary", summary)}
  {route_section(activity, streams, id_value)}
  {stat_list("Recorded details", recorded)}
  {profiles}
  {''.join(tables)}
</main>
</body>
</html>
"""


def main():
    ACTIVITY_DETAILS_DIR.mkdir(parents=True, exist_ok=True)
    count_written = 0
    for activity in iter_activity_dicts(ACTIVITIES_DIR):
        id_value = activity_id(activity)
        if id_value is None:
            continue
        output = ACTIVITY_DETAILS_DIR / f"{id_value}.html"
        content = render_detail(activity, load_streams(id_value), id_value)
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=ACTIVITY_DETAILS_DIR, suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(content)
        try:
            Path(temporary.name).replace(output)
        finally:
            Path(temporary.name).unlink(missing_ok=True)
        count_written += 1
    print(f"Wrote {count_written} activity detail pages to {ACTIVITY_DETAILS_DIR}")


if __name__ == "__main__":
    main()
