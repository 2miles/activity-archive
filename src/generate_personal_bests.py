"""Build an all-time personal bests report from archived Strava activities."""

from math import isfinite

from activity_archive.activity import activity_detail_link, activity_id, activity_start_local, activity_type, is_run
from activity_archive.archive import iter_activity_dicts
from activity_archive.paths import ACTIVITIES_DIR, PERSONAL_BESTS_HTML_PATH
from activity_archive.theme import EMBEDDED_REPORT_SPACING_CSS, ACTIVITY_ROW_LINK_CSS, THEME_CSS
from activity_archive.units import (
    meters_to_feet,
    meters_to_miles,
    safe_float,
    seconds_to_hhmmss,
    seconds_to_mmss,
)

RIDE_TYPES = {"Ride", "MountainBikeRide", "GravelRide", "EBikeRide", "EMountainBikeRide", "VirtualRide"}
EFFORTS = {"1 mile": "Fastest Mile", "5k": "Fastest 5K", "10k": "Fastest 10K"}
PODIUM_COLORS = {1: "gold", 2: "silver", 3: "bronze"}


def distance(value):
    return f"{meters_to_miles(value):,.2f}", "mi"


def elevation(value):
    return f"{meters_to_feet(value):,.0f}", "ft"


def duration(value):
    seconds = round(value)
    formatter = seconds_to_mmss if seconds < 3600 else seconds_to_hhmmss
    return formatter(seconds), ""


def positive_number(value):
    number = safe_float(value)
    return number if isfinite(number) and number > 0 else 0


def ranked_activities(activities, field):
    records = [
        (positive_number(activity.get(field)), activity)
        for activity in activities
    ]
    return sorted(
        (record for record in records if record[0]),
        key=lambda record: record[0],
        reverse=True,
    )[:5]


def fastest_efforts(runs):
    records = {name: [] for name in EFFORTS}
    for run in runs:
        efforts = run.get("best_efforts")
        if not isinstance(efforts, list):
            continue
        best_in_run = {}
        for effort in efforts:
            if not isinstance(effort, dict):
                continue
            name = str(effort.get("name", "")).strip().lower()
            elapsed = positive_number(effort.get("elapsed_time"))
            if name in EFFORTS and elapsed and elapsed < best_in_run.get(name, float("inf")):
                best_in_run[name] = elapsed
        for name, elapsed in best_in_run.items():
            records[name].append((elapsed, run))
    return {
        name: sorted(efforts, key=lambda record: record[0])[:5]
        for name, efforts in records.items()
    }


def rank_cell(rank):
    color = PODIUM_COLORS.get(rank)
    if not color:
        return f'<td class="rank">{rank}th</td>'
    place = {1: "1st", 2: "2nd", 3: "3rd"}[rank]
    return f"""<td class="rank">
      <svg class="trophy {color}" viewBox="0 0 24 24" role="img" aria-label="{place} place">
        <path d="M7 6H3v2a5 5 0 0 0 5 5m9-7h4v2a5 5 0 0 1-5 5M12 16v4m-4 0h8"
          fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>
        <path d="M7 4h10v6c0 4-2 6-5 6s-5-2-5-6z" fill="currentColor"/>
      </svg>
    </td>"""


def ranked_table(label, result_label, records, formatter):
    rows = []
    for rank, (value, activity) in enumerate(records, start=1):
        name = activity_detail_link(activity_id(activity), str(activity.get("name") or "Untitled activity"))
        started = activity_start_local(activity)
        date = started.strftime("%b %d, %Y") if started else "—"
        amount, unit = formatter(value)
        result = f"{amount} <small>{unit}</small>" if unit else amount
        rows.append(
            f'<tr>{rank_cell(rank)}<th scope="row">{name}</th>'
            f'<td class="date">{date}</td><td class="result">{result}</td></tr>'
        )

    heading = f"<h2>{label}</h2>"
    if not rows:
        return f'<section class="stat">{heading}<p class="empty">No record in the archive</p></section>'

    return f"""<section class="stat">
      {heading}
      <table aria-label="{label}">
        <thead><tr><th scope="col">Rank</th><th scope="col">Activity</th>
        <th scope="col">Date</th><th scope="col" class="result">{result_label}</th></tr></thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </section>"""


def render_report(activities):
    runs = [activity for activity in activities if is_run(activity)]
    rides = [activity for activity in activities if activity_type(activity) in RIDE_TYPES]
    hikes = [activity for activity in activities if activity_type(activity) == "Hike"]
    walks = [activity for activity in activities if activity_type(activity) == "Walk"]
    fastest = fastest_efforts(runs)
    panels = {
        "Run": "".join([
            *(ranked_table(label, "Time", fastest[name], duration) for name, label in EFFORTS.items()),
            ranked_table("Longest Run", "Distance", ranked_activities(runs, "distance"), distance),
            ranked_table("Longest Moving Time", "Time", ranked_activities(runs, "moving_time"), duration),
            ranked_table("Most Elevation Gain", "Gain", ranked_activities(runs, "total_elevation_gain"), elevation),
        ]),
        "Bike": "".join([
            ranked_table("Longest Ride", "Distance", ranked_activities(rides, "distance"), distance),
            ranked_table("Most Elevation Gain", "Gain", ranked_activities(rides, "total_elevation_gain"), elevation),
        ]),
        "Hike": "".join([
            ranked_table("Longest Hike", "Distance", ranked_activities(hikes, "distance"), distance),
            ranked_table("Most Elevation Gain", "Gain", ranked_activities(hikes, "total_elevation_gain"), elevation),
        ]),
        "Walk": ranked_table("Longest Walks", "Distance", ranked_activities(walks, "distance"), distance),
    }
    tabs = "".join(
        f'<button type="button" role="tab" id="tab-{name}" aria-controls="panel-{name}" '
        f'aria-selected="{str(index == 0).lower()}" tabindex="{0 if index == 0 else -1}">{name}</button>'
        for index, name in enumerate(panels)
    )
    sections = "".join(
        f'<section role="tabpanel" id="panel-{name}" aria-labelledby="tab-{name}" tabindex="0"'
        f'{" hidden" if index else ""}>{tables}</section>'
        for index, (name, tables) in enumerate(panels.items())
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Personal Bests</title>
<style>
{THEME_CSS}
{ACTIVITY_ROW_LINK_CSS}
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font: 400 1rem/1.45 Inter, ui-sans-serif, system-ui, sans-serif;
  }}
  main {{ width: min(100%, 1180px); margin: auto; padding: 20px 18px 48px; }}
  h1 {{ margin: 0 0 24px; font-size: clamp(2.5rem, 7vw, 5rem); line-height: 1; letter-spacing: -.055em; }}
  h1 em {{ color: var(--accent); }}
  [role="tablist"] {{ display: flex; gap: 6px; margin-bottom: 20px; }}
  [role="tab"] {{
    min-height: 44px;
    padding: 0 14px;
    font: inherit;
    font-weight: 650;
    color: var(--label);
    background: transparent;
    border: 1px solid var(--line);
    border-radius: 8px;
    cursor: pointer;
  }}
  [role="tab"][aria-selected="true"], [role="tab"]:active {{
    color: var(--accent);
    border-color: var(--accent);
    background: var(--panel);
  }}
  :focus-visible {{ outline: 2px solid var(--accent); outline-offset: 2px; }}
  .stat + .stat {{ margin-top: 36px; }}
  h2 {{
    margin: 0 0 8px;
    padding-bottom: 10px;
    border-bottom: 1px solid var(--accent);
    font-size: clamp(1.55rem, 5vw, 2.25rem);
    font-weight: 800;
    letter-spacing: -.035em;
    line-height: 1.1;
  }}
  table {{ width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }}
  th, td {{ padding: 10px 8px; text-align: left; border-bottom: 1px solid var(--line); }}
  thead th {{
    color: var(--label);
    font-size: .7rem;
    font-weight: 800;
    letter-spacing: .07em;
    text-transform: uppercase;
  }}
  tbody th {{ width: 100%; font-weight: 600; overflow-wrap: anywhere; }}
  .rank {{ white-space: nowrap; }}
  .trophy {{ width: 15px; height: 15px; vertical-align: -2px; }}
  .trophy.gold {{ color: var(--trophy-gold); }}
  .trophy.silver {{ color: var(--trophy-silver); }}
  .trophy.bronze {{ color: var(--trophy-bronze); }}
  .date {{ color: var(--label); font-size: .8rem; white-space: nowrap; }}
  .result {{ text-align: right; white-space: nowrap; font-weight: 700; }}
  small {{ color: var(--label); font-size: .75em; }}
  .empty {{ margin: 12px 0 0; color: var(--label); }}
  @media (hover: hover) and (pointer: fine) {{
    tbody tr:hover {{ background: var(--accent-wash); }}
  }}
  @media (max-width: 720px) {{
    .stat + .stat {{ margin-top: 32px; }}
  }}

  @media (max-width: 640px) {{
    main {{ padding-inline: 12px; }}
    [role="tab"] {{ flex: 1; padding-inline: 6px; }}
    th, td {{ padding-inline: 5px; }}
  }}
  #embedded:target > header {{ display: none; }}
{EMBEDDED_REPORT_SPACING_CSS}
</style>
</head>
<body>
<main id="embedded">
  <header><h1>Personal <em>Bests</em></h1></header>
  <div role="tablist" aria-label="Activity type">{tabs}</div>
  {sections}
</main>
<script>
  const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
  function activate(next) {{
    for (const tab of tabs) {{
      const selected = tab === next;
      tab.setAttribute('aria-selected', selected);
      tab.tabIndex = selected ? 0 : -1;
      document.getElementById(tab.getAttribute('aria-controls')).hidden = !selected;
    }}
    next.focus();
  }}
  tabs.forEach((tab, index) => {{
    tab.addEventListener('click', () => activate(tab));
    tab.addEventListener('keydown', (event) => {{
      const destinations = {{
        ArrowLeft: (index + tabs.length - 1) % tabs.length,
        ArrowRight: (index + 1) % tabs.length,
        Home: 0,
        End: tabs.length - 1,
      }};
      if (Object.hasOwn(destinations, event.key)) {{
        event.preventDefault();
        activate(tabs[destinations[event.key]]);
      }}
    }});
  }});
</script>
</body>
</html>
"""


def main():
    activities = list(iter_activity_dicts(ACTIVITIES_DIR))
    PERSONAL_BESTS_HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    PERSONAL_BESTS_HTML_PATH.write_text(render_report(activities), encoding="utf-8")
    print(f"Wrote {PERSONAL_BESTS_HTML_PATH}")


if __name__ == "__main__":
    main()
