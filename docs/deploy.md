# Update Activity Archive on the NAS

Pull the code, rebuild the container, regenerate the reports, and hard-refresh Firefox. Each step updates a different part of the app.

## 1. Pull the latest code and recreate the container

After pushing your changes to GitHub, SSH into the NAS and run:

```bash
cd /volume1/docker/activity-archive
git pull --ff-only
git log -1 --oneline

docker compose build --no-cache activity-archive
docker compose up -d --force-recreate activity-archive
docker compose ps
```

Check that the latest commit matches what you pushed. If the pull fails, resolve that before building. Run the recreate command once the build succeeds. If the NAS returns a Docker socket permission error, use `sudo docker-compose` in place of `docker compose` for those three commands.

The build compiles a fresh dashboard. The NAS keeps `archive/`, `derived/`, `.env`, and `token.json` in bind mounts, so those files survive container replacement.

Wait until the service is healthy, or check it directly:

```bash
curl http://127.0.0.1:8765/api/health
```

Expect `{"status":"ok"}`.

## 2. Refresh the generated reports

The dashboard is built into the image. The reports and activity detail pages are stored in the mounted `derived/` directory, so they can still look old after a successful container update.

You can use **Run Sync** in the dashboard if you also want to fetch new Strava data. To rebuild the reports from the archive already on the NAS, run:

```bash
sudo docker-compose exec -T activity-archive sh -ec '
  python src/generate_route_thumbnails.py --size 400
  python src/generate_activity_details.py
  python src/generate_activity_log_html.py
  python src/generate_run_log_html.py
  python src/generate_personal_bests.py
  python src/generate_running_volume.py
  python src/generate_run_distance_grid.py
  python src/generate_heatmaps.py
'
```

The detail-page generator can be quiet until it prints `Wrote … activity detail pages`. If it seems stuck, run `sudo docker top activity-archive` in a second SSH session to see which script is running. Activities without a saved route can still have detail pages. Expect the final line to say `Saved map:` followed by the output path.

## 3. Hard-refresh Firefox

Open `http://<nas-tailnet-name>:8765/` in your regular Firefox window. Open **Logs** and press **Ctrl+Shift+R** on Windows or Linux, or **⌘+Shift+R** on Mac. Check for the activity filter and click a row to verify its detail page opens.

If a report still looks stale, open its HTML directly. For Logs, use `http://<nas-tailnet-name>:8765/derived/reports/activity_log.html`. Hard-refresh that page, then reopen the report from the dashboard. If a private window shows the new report, focus on refreshing the regular browser session.

## If the container fails to start

```bash
sudo docker-compose ps
sudo docker-compose logs --tail=100 activity-archive
```
