# Activity Archive

A personal Strava archive with a dashboard you can run on your computer or NAS. Python saves activity and stream data as local JSON and builds reports from that archive. FastAPI serves the reports and the React dashboard.

## Screenshots

<p align="center">
  <img src="images/dashboard.png" width="32%" alt="Dashboard with sync status and report links">
  <img src="images/activity-logs.png" width="32%" alt="Activity Logs with monthly summaries and route thumbnails">
  <img src="images/activity-grids.png" width="32%" alt="Activity Grids with distance and active days by year">
</p>

![Activity Heatmaps showing color-coded walking, running, hiking, and biking routes across Portland](images/activity-heatmaps.png)

## What you can browse

| View | What it shows |
| --- | --- |
| **Logs** | Filter by activity type to see monthly summaries, activity-specific columns, and clickable rows with route thumbnails. |
| **Graphs** | Yearly charts of daily distance, with the same activity dropdown as Logs. |
| **Grids** | Daily distance in yearly calendar grids, with the same activity dropdown as Logs. |
| **Heatmaps** | Routes on an interactive map with activity and year filters. |
| **Personal Bests** | Top-five rankings for runs, rides, hikes, and walks, including archived running efforts, distance, and elevation gain. |
| **Activity details** | The route map, activity stats, mile splits, best efforts, segment efforts, and sensor charts where data is available. Open one from a log or Personal Bests. |
| **Exports** | CSV, plain-text logs, and a Markdown running log. |

## Run locally

From the repo root, create a Python virtual environment and build the frontend. The Docker image uses Python 3.11 and Node.js 20.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm --prefix web ci
npm --prefix web run build
.venv/bin/python -m uvicorn server.app:app --host 127.0.0.1 --port 8765
```

Open [http://127.0.0.1:8765/](http://127.0.0.1:8765/). If you already have an archive, copy it into `archive/` and generate the reports you want. Existing reports can be browsed without Strava credentials. For Vite development mode, see [Local server](docs/local-server.md).

## Connect Strava and import your history

1. Create a Strava API application with `localhost` as its authorization callback domain. Copy `.env.example` to `.env` and fill in `STRAVA_CLIENT_ID` and `STRAVA_CLIENT_SECRET`.
2. From the repo root, run `PYTHONPATH=src .venv/bin/python src/auth/auth_url.py` and open the printed URL. Approve access, then copy the `code` query parameter from the redirect to `http://localhost:8765/authorization`. The redirect may show a connection error, but you can still copy the code from the address bar.
3. Paste the code into `CODE` in `src/auth/exchange_code.py`, then run `PYTHONPATH=src .venv/bin/python src/auth/exchange_code.py` to create `token.json`. Keep `.env`, `token.json`, and the authorization code out of version control.

For an initial import, run these in batches. Backfill fills missing historical activities from oldest to newest. Stream export adds GPS and sensor data for activities already in the archive. Adjust the batch size and timing to your Strava API quota.

```bash
.venv/bin/python src/export_activities_json.py --backfill --limit 50 --sleep 0.2
.venv/bin/python src/export_streams_json.py --limit 50 --sleep 0.2
```

For routine updates, click **Run Sync** on the dashboard or run:

```bash
.venv/bin/python src/sync.py
```

Sync fetches new activities after the newest archived activity, downloads missing streams, and rebuilds the derived outputs. If the NAS holds your primary archive, run sync there.

## Rebuild from an existing archive

Run the generators directly to rebuild reports without calling Strava. For example, these commands regenerate thumbnails, activity details, Logs, and Personal Bests:

```bash
.venv/bin/python src/generate_route_thumbnails.py --size 400
.venv/bin/python src/generate_activity_details.py
.venv/bin/python src/generate_activity_log_html.py
.venv/bin/python src/generate_personal_bests.py
```

Activity details use existing street map images when available and fall back to an SVG route trace. To generate missing street maps, run `.venv/bin/python src/generate_route_maps.py` before generating details. Street map generation fetches map tiles.

Set `ACTIVITY_ARCHIVE_NOTES_DIR` in `.env` if you also want the Markdown running log mirrored to a notes directory.

## Deploy on a NAS

See the [Docker setup guide](docs/docker.md) for first-time setup and the [NAS update walkthrough](docs/deploy.md) for pulling changes, rebuilding the container, regenerating reports, and hard-refreshing Firefox. The archive and derived files live in NAS bind mounts, so they persist across container updates.

## Project layout

| Path | Purpose |
| --- | --- |
| `archive/activities/` | Canonical activity JSON. Refreshes preserve local metadata. |
| `archive/streams/` | Optional GPS and sensor streams by activity ID. |
| `archive/index/` | Helper index for backfill and refresh tracking. |
| `derived/` | Rebuildable CSV, reports, activity detail pages, maps, and thumbnails. |
| `src/` | Strava exporters, report generators, and the sync pipeline. |
| `server/` | FastAPI backend and sync controls. |
| `web/` | React dashboard built with Vite. |
