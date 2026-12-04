# FlyPath

FlyPath plans terrain-aware flights for a DJI Mini 5 Pro from open British Columbia LiDAR. You bring a bare-earth DEM and a canopy DSM clipped from [LidarBC](https://lidar.gov.bc.ca/), a drawn survey area, and one or more launch pads. The planner keeps photos inside that area, holds clearance above the canopy, caps height above the pad, and writes a DJI waypoint KMZ that takes off and lands on the same pad.

It was built with Grok and Grok Build. Research notes from that work are in `docs/research/`.

## What you can run

- `plan_survey.py` plans one survey folder. A folder whose `report.json` says `"survey_kind": "area"` gets a nadir grid. Any other folder gets a one-pad listing flight (an oblique ring, plus a grounds grid only when the lot is large enough).
- `flight_check.py` checks a KMZ against the DEM, the DSM, and the survey outline before anything is copied to a controller.
- `Field Book.bat` (or `field-book/field_server.py`) serves a local field book at `http://127.0.0.1:8766/`. It can accept a survey zip, run the planner, and load missions onto a DJI RC 2 over USB (Windows).
- `splat/` packages a trained Gaussian splat as RAD or 3D Tiles and opens it in a local viewer. No map token is set.

The area grid uses a separate QGIS plugin, `flypath_engine`, which is not in this repository. Set `FLYPATH_QGIS_PLUGIN` to the plugin directory. See `.env.example`. Listing flights that do not build the grounds grid do not need it.

## Run the tests

The tests build small grids and KMZ files in memory. They do not read survey rasters or call an external service.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

## Plan a survey

Install the planner libraries:

```bash
python -m pip install -r requirements.txt
```

Put these files in one folder. Rasters are EPSG:2955 (NAD83(CSRS) UTM zone 11N). They are gitignored and are not part of this repository.

| File | What it is |
|---|---|
| `dem_clip.tif` | Bare-earth DEM |
| `dsm_clip.tif` | Canopy surface, same window as the DEM |
| `survey_area.geojson` | Drawn area, WGS84 |
| `takeoff_zones.geojson` | Launch pads. Each feature needs `name`, `flight` (an integer), and `elevation_m` |
| `report.json` | Optional. `"survey_kind": "area"` selects the nadir grid |

```bash
python plan_survey.py --root path/to/survey --title "Survey" --prefix Survey
```

That writes `flights/*.kmz`, `flights/README.txt`, and `flight-plan.html` in the survey folder. Check a file before you fly it:

```bash
python flight_check.py check flights/Survey_pad01_A.kmz \
  --survey survey_area.geojson \
  --dem dem_clip.tif \
  --dsm dsm_clip.tif \
  --pad-z 500 \
  --home-lon -117.0 \
  --home-lat 50.0
```

`--pad-z` is the pad's ground elevation in metres. `--home-lon` and `--home-lat` are the pad, in WGS84. The numbers above are a synthetic point in UTM zone 11, not a site.

## Field book

On Windows, double-click `Field Book.bat`. It uses `python` on `PATH` and opens `http://127.0.0.1:8766/?job=survey`.

```bash
python field-book/field_server.py --job survey
```

The server binds to `127.0.0.1` only. Copy `.env.example` to `.env` if you want to override `FLYPATH_ROOT`, `FLYPATH_JOB`, or the QGIS plugin path. Nothing in this demo stores an API key. If you point a tool at a service, put the endpoint and the key in `.env`.

The controller card list is not included. `field-book/cards.json.example` is an empty list. Copy it to `field-book/cards.json` on your machine after you read the slots from your own RC. That file is gitignored.

## Splat viewer

```bash
python3 splat/serve_rad.py --port 8767 --directory splat
```

Open `http://127.0.0.1:8767/viewer.html?url=scene.rad`. Packaging steps are in `docs/research/splat-rad-packaging.md` and `docs/research/splat-3dtiles-packaging.md`.

## Not in this snapshot

These were left out so the demo is the planner, not a finished job:

- Finished survey kits, waypoint packages, and parcel boundaries
- The parcel lookup and slope page
- A controller mission card file
- DEM and DSM rasters, and point clouds (see `.gitignore`)

Bring your own LidarBC clips. The QGIS plugin stays installed in your QGIS profile.

## License

MIT. Copyright Lucas Crawford. See `LICENSE`.
