# GDAL axis-order audit — 2 Nov 2026

Read-only audit of this repo for the DEM elevation bug fixed in [hotosm/drone-tm#872](https://github.com/hotosm/drone-tm/pull/872) (merged 2026-10-29, fixes #718). No application code was changed.

## Reference pattern

`add_elevation_from_dem()` transformed each waypoint with OGR and then swapped the result:

```python
pointXYRasterCRS = transform.TransformPoint(geom.GetX(), geom.GetY())
mapX = pointXYRasterCRS[1]
mapY = pointXYRasterCRS[0]
```

That swap matches GDAL's default authority axis order only for a geographic CRS, where `TransformPoint` returns `(lat, lon)`. On a projected CRS (UTM, BC Albers / EPSG:3005, and the other LidarBC tile CRS codes) the authority order is already `(easting, northing)`. The swap then samples the wrong pixel, or a pixel outside the raster. The out-of-range read was stored as elevation `0`.

The fix calls `SetAxisMappingStrategy(OAMS_TRADITIONAL_GIS_ORDER)` on both the raster and the point spatial references, then keeps `mapX = pointXYRasterCRS[0]` and `mapY = pointXYRasterCRS[1]`. Their new test builds a synthetic EPSG:32644 raster, samples a known WGS84 point, and expects the pixel value `6`. The old swap returned `0`.

## Result

This repo does not have that bug. Nothing calls GDAL, OGR, or `osr`. Waypoint transforms that feed a sampler use pyproj with `always_xy=True` or proj4 in `(longitude, latitude)` order. Raster indexes use easting → column and northing → row. An out-of-raster or nodata cell becomes `None` or a nodata status. The samplers do not store it as elevation `0`.

One low-severity export fallback is recorded below. It writes a KML altitude of `0` after the sampler has already rejected the cell. Flight clearance does not read that altitude.

## What was checked

Searched the Python tree for `osgeo`, `gdal`, `ogr`, `OAMS_`, `always_xy`, `Transformer`, `rasterio`, `proj4`, `geotiff`, `TransformPoint`, `ApplyGeoTransform`, and `sample(`. This snapshot has no browser DEM page.

No `.tif` / `.tiff` DEM is in the repo, and there is no test harness. `pyproj` and `rasterio` are not installed in this environment, so `flight_check.sample` was not executed against a raster. geotiff.js `2.1.3` `getOrigin` / `getResolution` were checked against the tagged source (`src/geotiffimage.js` lines 823–864).

### Python elevation samples

All of these call `flight_check.sample` (`flight_check.py:58`).

| File | Lines | What it does |
|---|---|---|
| `flight_check.py` | 39–40, 58–66, 76–77, 164–166, 187–190 | `Transformer.from_crs("EPSG:4326", "EPSG:2955", always_xy=True)`. KML coordinates are read as `lon, lat` and passed in that order. Column is `(x - tf.c) / tf.a`, row is `(y - tf.f) / tf.e`, value is `arr[row, col]`. Out of range, non-finite, or `< -32000` returns `None`. `inspect_path` records `"has no elevation"` and does not invent a height. |
| `plan_kaslo.py` | 68–77, 92–93, 100–109, 165–184, 245–248 | Refuses a clip whose EPSG is anything other than 2955 before sampling. A pad with `sample(...) is None` raises `SystemExit`. A photo or leg on nodata is dropped (`"nodata"`), not flown at 0 m. |
| `plan_listing.py` | via `plan_kaslo.sample` | Samples after `bind()` has required EPSG:2955. |
| `plan_survey.py` | — | Process entry only. It does not sample. |
| `towers.py` | 64, 146, 154–155 | Lon/lat from the spectrum table go through `TO_UTM` (`always_xy=True`). DEM and DSM samples that miss the raster are stored as `None`. |

`flight_check.sample` uses only the north-up terms of the affine (`a`, `c`, `e`, `f`). A rotated or sheared geotransform (`b` or `d` nonzero) would be mis-indexed. LidarBC 1 m tiles are north-up. No such raster is in the tree.

`best_block` returns `0.0` when the stand list is empty. That `0.0` is metres of line-of-sight intrusion, not a DEM elevation. Stands are empty only when the pad cell and the nearby open cells all fail `sample`. A waypoint whose own cell fails still fails `watch_clear` with `"has no elevation"`.

### Browser elevation samples

This snapshot does not include a browser DEM or slope page. Elevation for planning is the Python path above: `flight_check.sample` on `dem_clip.tif` and `dsm_clip.tif` after `plan_kaslo.bind` has required EPSG:2955.

### Files with coordinates that do not sample a DEM

`field-book/field_book.py`, `field-book/field_server.py`, `field-book/book.html`, and `docs/research/tools/mini5pro_capture_calc.py`. These display tracks, parse KMZ heights, or compute capture geometry. They do not index a raster.

## Findings

No sampler in this snapshot hard-swaps a transform result. `plan_kaslo.load_pads` samples `dem_clip.tif` and raises if that sample is `None`. It does not invent an altitude of 0.

## Bug class from PR #872

No sampler hard-swaps a transform result, omits `always_xy` / traditional GIS axis order, or turns an out-of-raster read into elevation `0`.

The Python planners project WGS84 waypoints to EPSG:2955 and sample a raster in that CRS. `plan_kaslo.bind` (`plan_kaslo.py:71`) exits if `dem_clip.tif` or `dsm_clip.tif` is any other EPSG, including a BC Albers EPSG:3005 LidarBC tile. `flight_check.sample` on a mismatched projected CRS returns `None` (the UTM metres miss the tile) and the caller reports missing elevation. That is the opposite of the drone-tm silent `0`.
