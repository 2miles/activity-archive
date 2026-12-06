# Rebuild reports from an existing archive

These generators read `archive/activities/` and, where available, `archive/streams/`. They write to `derived/` and make no Strava API calls.

## Rebuild the dashboard reports

From the repo root, with the Python dependencies installed, run:

```bash
.venv/bin/python src/generate_route_thumbnails.py --size 400
.venv/bin/python src/generate_activity_details.py
.venv/bin/python src/generate_activity_log_html.py
.venv/bin/python src/generate_personal_bests.py
.venv/bin/python src/generate_running_volume.py
.venv/bin/python src/generate_run_distance_grid.py
.venv/bin/python src/generate_heatmaps.py
```

Generate thumbnails before Logs so the Map column can link to them. Activity details use existing street map images and fall back to an SVG route trace. To generate missing street maps, run `.venv/bin/python src/generate_route_maps.py` before generating details. Street map generation fetches map tiles.

For a Docker deployment, use the report rebuild command in the [NAS update walkthrough](deploy.md).

## Rebuild exports

```bash
.venv/bin/python src/generate_csv.py
.venv/bin/python src/generate_activity_log.py
.venv/bin/python src/generate_run_log.py
.venv/bin/python src/generate_run_log_md.py
```

Set `ACTIVITY_ARCHIVE_NOTES_DIR` in `.env` if you also want the Markdown running log mirrored to a notes directory.
