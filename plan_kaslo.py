"""Build flights from a drawn area and the pads in a survey folder.

plan_survey() plans one folder. A drawn area (report.json survey_kind "area")
uses build(), the nadir grid. Anything else uses the one-pad listing flight.

The folder already has dem_clip.tif and dsm_clip.tif. This script does not
build another canopy surface. It uses those rasters, stays inside the drawn
area, and sends every flight home to the pad it launched from. A connecting
leg may leave the drawn area. Heights are relative to that pad. Taking off
anywhere else makes them wrong.

Area grids call the separate QGIS FlyPath plugin. Set FLYPATH_QGIS_PLUGIN to
the plugin directory that contains flypath_engine. See .env.example.
"""
import argparse
import json
import math
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import flight_check
import kmz_shell
import towers
from shapely.geometry import Point

CLEAR = 30.0
CAP = 120.0
AGL = 80.0
MAX_POINTS = 190
MAX_PHOTOS = 150
MAX_SECONDS = 28 * 60
# A piece under this many photos is not its own battery when it can join
# another flight from the same pad. 2A/2B/2C were 15, 15, and 38 photos.
SHORT_PHOTOS = 40

TO_UTM = flight_check.TO_UTM
TO_LL = flight_check.TO_LL
ROOT = None
OUT = None
DEM = None
DEM_TF = None
DSM = None
DSM_TF = None
PARCEL = None
MAP_PAGE = None
MAP_TITLE = "Flights"
FILE_PREFIX = "Survey_"


def _import_grid():
    plugin = os.environ.get("FLYPATH_QGIS_PLUGIN", "").strip().strip('"')
    if plugin:
        sys.path.insert(0, plugin)
    try:
        from flypath_engine.grid import find_optimal_direction as direction
        from flypath_engine.grid import generate_grid as grid
    except ImportError:
        return None, None
    return direction, grid


find_optimal_direction, generate_grid = _import_grid()


def require_grid():
    if find_optimal_direction is None or generate_grid is None:
        raise SystemExit(
            "Area grids need the FlyPath QGIS plugin on this machine. "
            "Set FLYPATH_QGIS_PLUGIN to the plugin folder that contains flypath_engine. "
            "See .env.example."
        )


def bind(root, title, prefix, map_page):
    """Load one survey folder. Importing this file does not open a raster."""
    global ROOT, OUT, DEM, DEM_TF, DSM, DSM_TF, PARCEL
    global MAP_PAGE, MAP_TITLE, FILE_PREFIX
    import rasterio

    root = Path(root).resolve()
    dem_path = root / "dem_clip.tif"
    dsm_path = root / "dsm_clip.tif"
    area_path = root / "survey_area.geojson"
    zones_path = root / "takeoff_zones.geojson"
    for path in (dem_path, dsm_path, area_path, zones_path):
        if not path.is_file():
            raise SystemExit("Missing " + path.name)
    with rasterio.open(dem_path) as dem_src, rasterio.open(dsm_path) as dsm_src:
        dem_epsg = dem_src.crs.to_epsg() if dem_src.crs else None
        dsm_epsg = dsm_src.crs.to_epsg() if dsm_src.crs else None
        if dem_epsg != 2955 or dsm_epsg != 2955:
            raise SystemExit(
                "dem_clip.tif is EPSG:%s and dsm_clip.tif is EPSG:%s. "
                "This planner only accepts EPSG:2955 (UTM zone 11). "
                "It will not guess another zone."
                % (dem_epsg, dsm_epsg)
            )
        if (dem_src.width, dem_src.height, dem_src.transform) != (
            dsm_src.width, dsm_src.height, dsm_src.transform
        ):
            raise SystemExit("dsm_clip.tif is not the same window as dem_clip.tif.")
    DEM, DEM_TF = flight_check.load_raster(dem_path)
    DSM, DSM_TF = flight_check.load_raster(dsm_path)
    PARCEL = flight_check.load_parcels(area_path)
    ROOT = root
    OUT = root / "flights"
    MAP_PAGE = Path(map_page)
    MAP_TITLE = title
    FILE_PREFIX = prefix


def sample(arr, tf, x, y):
    return flight_check.sample(arr, tf, x, y)


def hx_of(amsl, pad_z):
    return round(amsl - pad_z, 1)


def load_pads():
    with open(ROOT / "takeoff_zones.geojson", encoding="utf-8") as handle:
        collection = json.load(handle)
    pads = []
    for feature in collection["features"]:
        lon, lat = feature["geometry"]["coordinates"]
        x, y = TO_UTM.transform(lon, lat)
        ground = sample(DEM, DEM_TF, x, y)
        if ground is None:
            raise SystemExit(feature["properties"]["name"] + " has no ground elevation")
        pads.append({
            "name": feature["properties"]["name"],
            "flight": int(feature["properties"]["flight"]),
            "lon": lon, "lat": lat, "x": x, "y": y,
            "z": ground,
            "page_z": float(feature["properties"]["elevation_m"]),
        })
    pads.sort(key=lambda pad: pad["flight"])
    return pads


def survey_area():
    with open(ROOT / "survey_area.geojson", encoding="utf-8") as handle:
        collection = json.load(handle)
    from shapely.geometry import shape
    poly = shape(collection["features"][0]["geometry"])
    ring = list(poly.exterior.coords)
    if ring[0] == ring[-1]:
        ring = ring[:-1]
    holes = []
    for hole in poly.interiors:
        coords = list(hole.coords)
        if coords[0] == coords[-1]:
            coords = coords[:-1]
        holes.append([{"longitude_deg": lon, "latitude_deg": lat} for lon, lat in coords])
    return {
        "exterior": [{"longitude_deg": lon, "latitude_deg": lat} for lon, lat in ring],
        "holes": holes,
    }


def water_mask_z():
    """Open water sits on the lowest flat bare cells. Town streets sit higher."""
    import numpy as np
    from shapely import contains_xy

    step = 8
    rows = np.arange(0, DEM.shape[0], step)
    cols = np.arange(0, DEM.shape[1], step)
    rr, cc = np.meshgrid(rows, cols, indexing="ij")
    bare = DEM[rr, cc]
    canopy = DSM[rr, cc]
    flat = (bare > -32000) & (canopy > -32000) & ((canopy - bare) <= 1.0)
    if not flat.any():
        return None
    xs = DEM_TF.c + (cc[flat] + 0.5) * DEM_TF.a
    ys = DEM_TF.f + (rr[flat] + 0.5) * DEM_TF.e
    inside = contains_xy(PARCEL, xs, ys)
    if not inside.any():
        return None
    low = float(bare[flat][inside].min())
    print(f"water cells {int(inside.sum())} lowest {low:.2f}", flush=True)
    return low + 1.2


def plan_photo(lon, lat, index, pads, water_z, shift=True):
    x, y = TO_UTM.transform(lon, lat)
    if shift:
        hit = towers.over(x, y)
        if hit is not None:
            for nx, ny in towers.shift_candidates(hit, x, y):
                nlon, nlat = TO_LL.transform(nx, ny)
                photo, _reason = plan_photo(nlon, nlat, index, pads, water_z, shift=False)
                if photo is not None:
                    photo["off_tower"] = towers.short_name(hit)
                    return photo, None
            return None, "tower"
    if towers.over(x, y) is not None:
        return None, "tower"
    if flight_check.outside_m(PARCEL, x, y) > 1.0:
        return None, "outside"
    bare = sample(DEM, DEM_TF, x, y)
    canopy = sample(DSM, DSM_TF, x, y)
    if bare is None or canopy is None:
        return None, "nodata"
    peak, _dist = flight_check.window_peak(DSM, DSM_TF, x, y, flight_check.CROWN_RADIUS_M)
    near, _near = flight_check.window_peak(DSM, DSM_TF, x, y, flight_check.NEAR_RADIUS_M)
    peak, near = towers.raise_windows(x, y, peak, near)
    best = None
    height_ok = False
    for pad in pads:
        floor = canopy + CLEAR
        if floor > pad["z"] + CAP + 0.05:
            continue
        amsl = max(bare + AGL, floor)
        if amsl > pad["z"] + CAP:
            amsl = floor
        if amsl - bare > 122.2:
            continue
        height = hx_of(amsl, pad["z"])
        if height > CAP or height <= 2 or pad["z"] + height < floor - 0.05:
            continue
        height_ok = True
        if peak is not None and pad["z"] + height - peak < flight_check.CROWN_CLEAR_M:
            continue
        if near is not None and pad["z"] + height - near < flight_check.NEAR_CLEAR_M:
            continue
        dist = math.hypot(x - pad["x"], y - pad["y"])
        if best is None or dist < best[0]:
            best = (dist, pad, height, pad["z"] + height)
    if best is None:
        return None, "crown" if height_ok else "cap"
    _dist, pad, height, amsl = best
    return {
        "lon": lon, "lat": lat, "x": x, "y": y,
        "h": height, "amsl": amsl, "photo": True, "src": index,
        "pad": pad["flight"],
    }, None


def stands_for(pad):
    stands = [{"name": "pad", "x": pad["x"], "y": pad["y"], "eye": pad["z"] + flight_check.EYE_M}]
    for bearing in range(0, 360, 45):
        rad = math.radians(bearing)
        for dist in (20, 40):
            x = pad["x"] + math.sin(rad) * dist
            y = pad["y"] + math.cos(rad) * dist
            if flight_check.outside_m(PARCEL, x, y) > 1:
                continue
            bare = sample(DEM, DEM_TF, x, y)
            canopy = sample(DSM, DSM_TF, x, y)
            if bare is None or canopy is None or canopy - bare > 4:
                continue
            stands.append({"name": f"b{bearing}d{dist}", "x": x, "y": y, "eye": bare + flight_check.EYE_M})
    return stands


def worst_between(a, b, pad_z):
    dist = math.hypot(b["x"] - a["x"], b["y"] - a["y"])
    steps = max(1, int(round(dist / 2.0)))
    worst = None
    for step in range(1, steps):
        t = step / steps
        x = a["x"] + t * (b["x"] - a["x"])
        y = a["y"] + t * (b["y"] - a["y"])
        bare = sample(DEM, DEM_TF, x, y)
        canopy = sample(DSM, DSM_TF, x, y)
        if bare is None or canopy is None:
            return "nodata", None
        canopy = towers.mast_canopy(x, y, canopy)
        amsl = a["amsl"] + t * (b["amsl"] - a["amsl"])
        need = canopy + CLEAR
        if need > pad_z + CAP + 0.05 or amsl > pad_z + CAP + 0.05 or amsl - bare > 122.2:
            return "blocked", None
        deficit = need - amsl
        if worst is None or deficit > worst[0]:
            height = hx_of(need, pad_z)
            if height > CAP or pad_z + height - bare > 122.2:
                return "blocked", None
            lon, lat = TO_LL.transform(x, y)
            worst = (deficit, {
                "lon": lon, "lat": lat, "x": x, "y": y,
                "h": height, "amsl": pad_z + height,
                "photo": False, "src": "climb", "pad": a["pad"],
            })
    return "ok", worst


def connect(a, b, pad_z):
    points = [a, b]
    for _ in range(24):
        changed = False
        nxt = [points[0]]
        for left, right in zip(points, points[1:]):
            status, worst = worst_between(left, right, pad_z)
            if status != "ok":
                return None
            if worst and worst[0] > 0.4:
                nxt.append(worst[1])
                changed = True
            nxt.append(right)
        points = nxt
        if not changed:
            return points
    return None


def route_xy(a, b, limit_m):
    """Straight run between the two points.

    The leg may leave the drawn area. Photos are still planned inside it.
    limit_m is the cap on the flown length, applied by the caller.
    """
    del limit_m
    return [a, b]


def same_spot(a, b):
    return abs(a["lon"] - b["lon"]) < 1e-7 and abs(a["lat"] - b["lat"]) < 1e-7 and abs(a["h"] - b["h"]) < 0.05


def join_paths(pieces):
    out = []
    for piece in pieces:
        if not piece:
            continue
        if out and same_spot(out[-1], piece[0]):
            if piece[0]["photo"]:
                out[-1]["photo"] = True
            piece = piece[1:]
        out.extend(piece)
    return out


def follow_route(a, b, route, pad_z, shoulders):
    if len(route) == 2:
        return connect(a, b, pad_z)
    points = [a]
    last = len(route) - 1
    for index, (x, y) in enumerate(route[1:-1], start=1):
        t = index / last
        amsl = a["amsl"] + t * (b["amsl"] - a["amsl"])
        lon, lat = TO_LL.transform(x, y)
        kind = "tower" if (round(x, 1), round(y, 1)) in shoulders else "via"
        points.append({
            "lon": lon, "lat": lat, "x": x, "y": y,
            "h": hx_of(amsl, pad_z), "amsl": pad_z + hx_of(amsl, pad_z),
            "photo": False, "src": kind, "pad": a["pad"],
        })
    points.append(b)
    pieces = []
    for left, right in zip(points, points[1:]):
        part = connect(left, right, pad_z)
        if part is None:
            return None
        pieces.append(part)
    return join_paths(pieces)


def path_legal(path, pad_z):
    """True when the polyline keeps the canopy clearance, the pad cap, and 122 m AGL.

    Leaving the drawn area is allowed. A corner that sits on a taller crown
    is not, because that used to come back as a route and then fail the checker.
    """
    if not path:
        return False
    samples = []
    for index, point in enumerate(path):
        if point["h"] > CAP + 0.05:
            return False
        samples.append((point["x"], point["y"], point["amsl"]))
        if index == 0:
            continue
        left = path[index - 1]
        dist = math.hypot(point["x"] - left["x"], point["y"] - left["y"])
        steps = max(1, int(round(dist / 5.0)))
        for step in range(1, steps):
            t = step / steps
            samples.append((
                left["x"] + t * (point["x"] - left["x"]),
                left["y"] + t * (point["y"] - left["y"]),
                left["amsl"] + t * (point["amsl"] - left["amsl"]),
            ))
    for x, y, amsl in samples:
        bare = sample(DEM, DEM_TF, x, y)
        canopy = sample(DSM, DSM_TF, x, y)
        if bare is None or canopy is None:
            return False
        canopy = towers.mast_canopy(x, y, canopy)
        if amsl - canopy < flight_check.CLEAR_M - 0.5:
            return False
        if amsl - bare > 122.2 or amsl > pad_z + CAP + 0.05:
            return False
    return True


def _clear_of_masts(ax, ay, bx, by):
    for site in towers.SITES:
        dist, _along = towers.segment_hit(ax, ay, bx, by, site["x"], site["y"])
        if dist < towers.OVER_M - 0.05:
            return False
    return True


def _via_point(x, y, pad_z, pad_id):
    """A non-photo corner: 30 m above the canopy, under the pad cap and under 122.2 m AGL.

    It may sit outside the drawn area when that is where the trees are low enough.
    """
    bare = sample(DEM, DEM_TF, x, y)
    canopy = sample(DSM, DSM_TF, x, y)
    if bare is None or canopy is None:
        return None
    canopy = towers.mast_canopy(x, y, canopy)
    floor = canopy + CLEAR
    if floor > pad_z + CAP + 0.05 or floor - bare > 122.2:
        return None
    height = hx_of(floor, pad_z)
    if height > CAP or height <= 2 or pad_z + height < floor - 0.05:
        return None
    if pad_z + height - bare > 122.2:
        return None
    peak, _dist = flight_check.window_peak(DSM, DSM_TF, x, y, flight_check.CROWN_RADIUS_M)
    if peak is not None and pad_z + height - peak < flight_check.CROWN_CLEAR_M:
        return None
    lon, lat = TO_LL.transform(x, y)
    return {
        "lon": lon, "lat": lat, "x": x, "y": y,
        "h": height, "amsl": pad_z + height,
        "photo": False, "src": "shoulder", "pad": pad_id,
    }


def shoulder_link(a, b, pad_z, limit_m):
    """One sideways corner when the straight run cannot clear the canopy.

    Both halves go through connect() only. A corner that is itself blocked
    does not grow another corner. The shortest corner that clears the canopy,
    stays off a mast, and stays under limit_m is the one that flies.
    """
    dx = b["x"] - a["x"]
    dy = b["y"] - a["y"]
    dist = math.hypot(dx, dy)
    if dist < 8.0:
        return None
    px = -dy / dist
    py = dx / dist
    best = None
    for frac in (0.25, 0.4, 0.5, 0.6, 0.75):
        mx = a["x"] + frac * dx
        my = a["y"] + frac * dy
        for sign in (1.0, -1.0):
            for off in (8.0, 12.0, 18.0, 25.0, 35.0, 50.0, 70.0, 90.0):
                x = mx + sign * px * off
                y = my + sign * py * off
                if not _clear_of_masts(a["x"], a["y"], x, y) or not _clear_of_masts(x, y, b["x"], b["y"]):
                    continue
                via = _via_point(x, y, pad_z, a["pad"])
                if via is None:
                    continue
                left = connect(a, via, pad_z)
                if left is None:
                    continue
                right = connect(via, b, pad_z)
                if right is None:
                    continue
                path = join_paths([left, right])
                length = 0.0
                for left_pt, right_pt in zip(path, path[1:]):
                    length += math.hypot(right_pt["x"] - left_pt["x"], right_pt["y"] - left_pt["y"])
                if length > limit_m or not path_legal(path, pad_z):
                    continue
                if best is None or length < best[0]:
                    best = (length, path)
    if best is None:
        return None
    return best[1]


def link(a, b, pad_z, limit_m):
    route = route_xy((a["x"], a["y"]), (b["x"], b["y"]), limit_m)
    if route:
        bent, shoulders = towers.bend_route(route)
        if shoulders:
            path = follow_route(a, b, bent, pad_z, shoulders)
            if path is not None and path_legal(path, pad_z):
                return path
        path = follow_route(a, b, route, pad_z, ())
        if path is not None and path_legal(path, pad_z):
            return path
    # The straight run cannot clear the canopy. One corner around it.
    return shoulder_link(a, b, pad_z, limit_m)


def pad_point(pad):
    return {
        "lon": pad["lon"], "lat": pad["lat"], "x": pad["x"], "y": pad["y"],
        "h": min(80.0, CAP), "amsl": pad["z"] + min(80.0, CAP),
        "photo": False, "src": "pad", "pad": pad["flight"],
    }


def pitch_of(point):
    try:
        return float(point.get("pitch", -90.0))
    except (TypeError, ValueError):
        return -90.0


def pitch_text(angle):
    angle = float(angle)
    if abs(angle - round(angle)) < 1e-6:
        return str(int(round(angle)))
    return f"{angle:.1f}"


def signed_heading(angle):
    """DJI heading is degrees clockwise from north, in (-180, 180]."""
    value = (float(angle) + 180.0) % 360.0 - 180.0
    if value == -180.0 or value == 0.0:
        return 180.0 if value == -180.0 else 0.0
    return value


def opening_pitch(mission):
    """The gimbal angle commanded at the launch point.

    A nadir flight has no pitch key, so this stays -90. A listing ring
    looks ahead to the first photo and tips during the climb.
    """
    for point in mission:
        if point.get("photo"):
            return pitch_of(point)
    if mission:
        return pitch_of(mission[0])
    return -90.0


def mission_seconds(path):
    """Air time at 5 m/s.

    The camera will not shoot again until 5 seconds after the last photo.
    That gap runs while the aircraft is flying. It waits out only the
    remainder, and only when it reaches the next photo early. The first
    three seconds are the gimbal tipping to the first photo's pitch.
    A later pitch change, such as the top-down after an oblique ring,
    costs another three seconds.
    """
    seconds = 3.0
    last_photo = None
    commanded = opening_pitch(path)
    if path and path[0].get("photo"):
        last_photo = seconds
    for left, right in zip(path, path[1:]):
        seconds += math.hypot(right["x"] - left["x"], right["y"] - left["y"]) / 5.0
        if not right.get("photo"):
            continue
        pitch = pitch_of(right)
        if abs(pitch - commanded) > 0.1:
            seconds += 3.0
            commanded = pitch
        if last_photo is not None and seconds - last_photo < 5.0:
            seconds += 5.0 - (seconds - last_photo)
        last_photo = seconds
    return seconds


def path_stats(path):
    dist = 0.0
    for left, right in zip(path, path[1:]):
        dist += math.hypot(right["x"] - left["x"], right["y"] - left["y"])
    photos = sum(1 for point in path if point["photo"])
    seconds = mission_seconds(path)
    return {"points": len(path), "photos": photos, "seconds": seconds,
            "minutes": round(seconds / 60.0, 1), "km": round(dist / 1000.0, 2)}


def build_mission(photos, pad):
    home = pad_point(pad)
    # The launch point itself must clear the trees under the pad.
    bare = sample(DEM, DEM_TF, pad["x"], pad["y"])
    canopy = sample(DSM, DSM_TF, pad["x"], pad["y"])
    if bare is None or canopy is None:
        return None
    floor = canopy + CLEAR
    if home["amsl"] < floor:
        height = hx_of(floor, pad["z"])
        if height > CAP:
            return None
        home["h"] = height
        home["amsl"] = pad["z"] + height
    outbound = link(home, photos[0], pad["z"], 5000)
    if outbound is None:
        return None
    body = [photos[0]]
    for left, right in zip(photos, photos[1:]):
        straight = math.hypot(right["x"] - left["x"], right["y"] - left["y"])
        joined = link(left, right, pad["z"], max(straight * 2.0, straight + 80.0))
        if joined is None:
            return None
        body.extend(joined[1:])
    inbound = link(body[-1], home, pad["z"], 5000)
    if inbound is None:
        return None
    path = join_paths([outbound, body, inbound])
    if not same_spot(path[-1], home):
        path.append(home)
    return path


def accept(path, pad, stands):
    stats = path_stats(path)
    if stats["points"] > MAX_POINTS or stats["photos"] > MAX_PHOTOS or stats["seconds"] > MAX_SECONDS:
        return None
    report = flight_check.inspect_path(
        path, PARCEL, DEM, DEM_TF, DSM, DSM_TF, pad["z"], stands,
        fail_outside=False, los="photo",
    )
    if report["failures"]:
        return None
    stats["report"] = report
    return stats


def try_mission(photos, pad, stands):
    if not photos:
        return None
    path = build_mission(photos, pad)
    if path is None:
        return None
    stats = accept(path, pad, stands)
    if stats is None:
        return None
    return path, stats


def seconds_guess(photos, pad):
    if not photos:
        return 0
    points = [{"x": pad["x"], "y": pad["y"], "photo": False}]
    points.extend(photos)
    points.append({"x": pad["x"], "y": pad["y"], "photo": False})
    return mission_seconds(points)


def _attempt(photos, pad, stands):
    if not photos or len(photos) > MAX_PHOTOS or seconds_guess(photos, pad) > MAX_SECONDS:
        return None
    return try_mission(photos, pad, stands)


def pack_pad(photos, pad, stands):
    """Longest checker-clean prefix, then the next battery from the same pad."""
    chunks = []
    skipped = []
    index = 0
    total = len(photos)
    while index < total:
        best_count = 0
        best = None
        count = 1
        fail_at = None
        while index + count <= total:
            built = _attempt(photos[index:index + count], pad, stands)
            if built is None:
                fail_at = count
                break
            best_count = count
            best = built
            count = max(count + 1, count * 2)
        upper = fail_at if fail_at is not None else (total - index + 1)
        if best_count + 1 < upper:
            lo = best_count
            hi = upper
            while lo + 1 < hi:
                mid = (lo + hi) // 2
                built = _attempt(photos[index:index + mid], pad, stands)
                if built is None:
                    hi = mid
                else:
                    lo = mid
                    best = built
                    best_count = mid
        if best is None:
            skipped.append(photos[index])
            print(f"    skip photo {photos[index]['src']}", flush=True)
            index += 1
            continue
        chunks.append(photos[index:index + best_count])
        stats = best[1]
        print(
            f"    {pad['name']} part {len(chunks)} photos {best_count} "
            f"points {stats['points']} min {stats['minutes']}",
            flush=True,
        )
        index += best_count
    return chunks, skipped


def consolidate(chunks, skipped, pad, stands):
    """Fold a short fragment into another flight from the same pad when it still passes."""
    chunks = [list(chunk) for chunk in chunks if chunk]
    changed = True
    while changed:
        changed = False
        for index, chunk in enumerate(chunks):
            if len(chunk) >= SHORT_PHOTOS:
                continue
            for host_index, host in enumerate(chunks):
                if host_index == index or not host:
                    continue
                if len(host) + len(chunk) > MAX_PHOTOS:
                    continue
                for candidate in (host + chunk, chunk + host):
                    built = _attempt(candidate, pad, stands)
                    if built is None:
                        continue
                    chunks[host_index] = candidate
                    chunks[index] = []
                    changed = True
                    print(
                        f"    merged {len(chunk)} photos into {len(candidate)} on {pad['name']}",
                        flush=True,
                    )
                    break
                if changed:
                    break
            if changed:
                break
        chunks = [chunk for chunk in chunks if chunk]
    still = []
    for photo in skipped:
        placed = False
        for host_index, host in enumerate(chunks):
            if len(host) >= MAX_PHOTOS:
                continue
            for candidate in (host + [photo], [photo] + host):
                built = _attempt(candidate, pad, stands)
                if built is None:
                    continue
                chunks[host_index] = candidate
                placed = True
                print(f"    rescued photo {photo['src']} onto {pad['name']}", flush=True)
                break
            if placed:
                break
        if not placed:
            still.append(photo)
    missions = []
    for chunk in chunks:
        built = _attempt(chunk, pad, stands)
        if built is None:
            raise SystemExit(f"{pad['name']} lost a flight while joining short pieces")
        missions.append(built)
    return missions, still


def placemark(idx, point, group_id, gimbal):
    pitch = pitch_text(pitch_of(point))
    if point.get("heading") is None:
        heading_mode = "followWayline"
        heading_angle = "0"
        heading_enable = "0"
    else:
        heading_mode = "smoothTransition"
        heading_angle = f"{signed_heading(point['heading']):.1f}"
        heading_enable = "1"
    actions = ""
    if gimbal or point["photo"]:
        inner = ""
        action_id = 0
        if gimbal:
            inner += f"""          <wpml:action>
            <wpml:actionId>{action_id}</wpml:actionId>
            <wpml:actionActuatorFunc>gimbalRotate</wpml:actionActuatorFunc>
            <wpml:actionActuatorFuncParam>
              <wpml:gimbalHeadingYawBase>aircraft</wpml:gimbalHeadingYawBase>
              <wpml:gimbalRotateMode>absoluteAngle</wpml:gimbalRotateMode>
              <wpml:gimbalPitchRotateEnable>1</wpml:gimbalPitchRotateEnable>
              <wpml:gimbalPitchRotateAngle>{pitch}</wpml:gimbalPitchRotateAngle>
              <wpml:gimbalRollRotateEnable>0</wpml:gimbalRollRotateEnable><wpml:gimbalRollRotateAngle>0</wpml:gimbalRollRotateAngle>
              <wpml:gimbalYawRotateEnable>0</wpml:gimbalYawRotateEnable><wpml:gimbalYawRotateAngle>0</wpml:gimbalYawRotateAngle>
              <wpml:gimbalRotateTimeEnable>1</wpml:gimbalRotateTimeEnable><wpml:gimbalRotateTime>3.0</wpml:gimbalRotateTime>
              <wpml:payloadPositionIndex>0</wpml:payloadPositionIndex>
            </wpml:actionActuatorFuncParam>
          </wpml:action>
"""
            action_id += 1
        if point["photo"]:
            inner += f"""          <wpml:action>
            <wpml:actionId>{action_id}</wpml:actionId>
            <wpml:actionActuatorFunc>takePhoto</wpml:actionActuatorFunc>
            <wpml:actionActuatorFuncParam>
              <wpml:payloadPositionIndex>0</wpml:payloadPositionIndex>
            </wpml:actionActuatorFuncParam>
          </wpml:action>
"""
        actions = f"""        <wpml:actionGroup>
          <wpml:actionGroupId>{group_id}</wpml:actionGroupId>
          <wpml:actionGroupStartIndex>{idx}</wpml:actionGroupStartIndex>
          <wpml:actionGroupEndIndex>{idx}</wpml:actionGroupEndIndex>
          <wpml:actionGroupMode>sequence</wpml:actionGroupMode>
          <wpml:actionTrigger>
            <wpml:actionTriggerType>reachPoint</wpml:actionTriggerType>
          </wpml:actionTrigger>
{inner}        </wpml:actionGroup>
"""
    return f"""      <Placemark>
        <Point>
          <coordinates>
            {point['lon']:.8f},{point['lat']:.8f}
          </coordinates>
        </Point>
        <wpml:index>{idx}</wpml:index>
        <wpml:executeHeight>{point['h']:.1f}</wpml:executeHeight>
        <wpml:waypointSpeed>5.0</wpml:waypointSpeed>
        <wpml:waypointHeadingParam>
          <wpml:waypointHeadingMode>{heading_mode}</wpml:waypointHeadingMode>
          <wpml:waypointHeadingAngle>{heading_angle}</wpml:waypointHeadingAngle>
          <wpml:waypointPoiPoint>0.000000,0.000000,0.000000</wpml:waypointPoiPoint>
          <wpml:waypointHeadingAngleEnable>{heading_enable}</wpml:waypointHeadingAngleEnable>
          <wpml:waypointHeadingPathMode>followBadArc</wpml:waypointHeadingPathMode>
          <wpml:waypointHeadingPoiIndex>0</wpml:waypointHeadingPoiIndex>
        </wpml:waypointHeadingParam>
        <wpml:waypointTurnParam>
          <wpml:waypointTurnMode>toPointAndStopWithDiscontinuityCurvature</wpml:waypointTurnMode>
          <wpml:waypointTurnDampingDist>0</wpml:waypointTurnDampingDist>
        </wpml:waypointTurnParam>
        <wpml:useStraightLine>1</wpml:useStraightLine>
{actions}        <wpml:waypointGimbalHeadingParam>
          <wpml:waypointGimbalPitchAngle>{pitch}</wpml:waypointGimbalPitchAngle>
          <wpml:waypointGimbalYawAngle>0</wpml:waypointGimbalYawAngle>
        </wpml:waypointGimbalHeadingParam>
      </Placemark>
"""


def splice(xml_text, body):
    start = xml_text.find("      <Placemark>")
    end = xml_text.rfind("      </Placemark>")
    if start < 0 or end < 0:
        raise RuntimeError("shell has no placemarks")
    end += len("      </Placemark>")
    return xml_text[:start] + body.rstrip() + "\n" + xml_text[end:]


def write_kmz(path, mission, label):
    marks = []
    group = 1
    commanded = None
    for idx, point in enumerate(mission):
        gimbal = False
        if commanded is None:
            gimbal = True
            commanded = opening_pitch(mission)
        elif point.get("photo") and abs(pitch_of(point) - commanded) > 0.1:
            gimbal = True
            commanded = pitch_of(point)
        marked = dict(point)
        marked["pitch"] = commanded
        marks.append(placemark(idx, marked, group if (gimbal or point.get("photo")) else 0, gimbal))
        if gimbal or point.get("photo"):
            group += 1
    body = "\n".join(marks)
    members = {
        "wpmz/template.kml": kmz_shell.TEMPLATE_KML,
        "wpmz/waylines.wpml": kmz_shell.WAYLINES_WPML,
    }
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as dst:
        for item, text in members.items():
            text = re.sub(
                r"<wpml:author>[^<]*</wpml:author>",
                "<wpml:author>" + label + "</wpml:author>",
                text,
                count=1,
            )
            dst.writestr(item, splice(text, body))
    for member in ("wpmz/template.kml", "wpmz/waylines.wpml"):
        text = zipfile.ZipFile(path).read(member).decode("utf-8")
        if "waypointHeadingPoiPoint" in text:
            raise RuntimeError(path.name + " wrote the invalid heading tag")
        if member.endswith("template.kml") and f"<wpml:author>{label}</wpml:author>" not in text:
            raise RuntimeError(path.name + " lost its name")
        ET.fromstring(text.encode("utf-8"))


def write_map(flights, pads):
    payload = []
    for item in flights:
        stats = path_stats(item["path"])
        payload.append({
            "name": item["label"],
            "pad": item["pad"]["name"],
            "minutes": stats["minutes"],
            "photos": stats["photos"],
            "waypoints": stats["points"],
            "km": stats["km"],
            "max_m": round(max(point["h"] for point in item["path"]), 1),
            "points": [[p["lat"], p["lon"], p["h"], p["photo"]] for p in item["path"]],
        })
    pad_payload = [{
        "name": pad["name"], "n": pad["flight"],
        "lat": pad["lat"], "lon": pad["lon"], "z": round(pad["z"], 1),
    } for pad in pads]
    with open(ROOT / "survey_area.geojson", encoding="utf-8") as handle:
        area = json.load(handle)
    if MAP_PAGE is None:
        raise RuntimeError("bind the survey before writing the map")
    page = MAP_PAGE
    if pad_payload:
        center_lat = pad_payload[0]["lat"]
        center_lon = pad_payload[0]["lon"]
    else:
        center_lat, center_lon = _area_center(area)
    safe_title = (MAP_TITLE or "Flights").replace("&", "").replace("<", "").replace(">", "")
    html = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>__TITLE__</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
  * { box-sizing: border-box; }
  .leaflet-container, .leaflet-container * { box-sizing: content-box; }
  html, body { margin: 0; height: 100%; font: 14px/1.4 sans-serif; }
  #map { position: absolute; inset: 0; }
  .legend { position: absolute; z-index: 500; top: 12px; left: 12px; bottom: 12px; width: 292px; background: rgba(20,24,20,.92); color: #f4f1e4; padding: 10px 8px; border-radius: 8px; overflow: auto; }
  .legend strong { display: block; padding: 0 6px 6px; }
  .legend p, .summary { margin: 0 6px 8px; color: #c9c3b2; font-size: 12px; }
  .summary { color: #f4f1e4; }
  .pad-head { margin: 10px 6px 2px; font-weight: 700; }
  .flight { display: flex; align-items: flex-start; gap: 8px; width: 100%; text-align: left; background: transparent; color: inherit; border: 0; border-radius: 6px; padding: 4px 6px; cursor: pointer; font: inherit; }
  .flight:hover, .flight.on { background: rgba(255,255,255,.14); }
  .flight.dim { opacity: 0.4; }
  .swatch { width: 12px; height: 12px; border-radius: 2px; flex: 0 0 auto; margin-top: 3px; }
  .flight small, .flight .meta { color: #c9c3b2; }
  .flight .meta { display: block; font-style: normal; font-size: 12px; }
  .show-all { margin: 0 6px 8px; background: transparent; color: #ffe14a; border: 1px solid #ffe14a; border-radius: 6px; padding: 4px 8px; cursor: pointer; font: inherit; }
  .pad-num { background: none; border: 0; }
  .pad-num span { display: flex; align-items: center; justify-content: center; width: 22px; height: 22px; border-radius: 11px; background: #fff8e8; color: #111; font: 700 11px/1 sans-serif; border: 2px solid #111; box-sizing: border-box; }
  .fly-arrow { background: none !important; border: none !important; pointer-events: none; }
  .fly-arrow div { width: 100%; height: 100%; transform-origin: 50% 50%; }
</style></head><body>
<div id="map"></div><div class="legend" id="legend"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const FLIGHTS = __FLIGHTS__;
const PADS = __PADS__;
const AREA = __AREA__;
const map = L.map('map', { zoomControl: false }).setView([__LAT__, __LON__], 14);
L.control.zoom({ position: 'topright' }).addTo(map);
L.tileLayer('https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', { maxZoom: 19, attribution: 'Esri' }).addTo(map);
const bounds = [];
function rings(geometry) {
  if (geometry.type === 'Polygon') return geometry.coordinates;
  if (geometry.type === 'MultiPolygon') return geometry.coordinates.flat();
  return [];
}
AREA.features.forEach((feature) => rings(feature.geometry).forEach((ring) => {
  const latlngs = ring.map(([lon, lat]) => [lat, lon]);
  L.polygon(latlngs, { color: '#f4f1e4', weight: 2, fill: false }).addTo(map);
  latlngs.forEach((pair) => bounds.push(pair));
}));
const colors = ['#ff9f1c','#ffe14a','#2f6fed','#39ffb0','#e85d4c','#c77dff','#ffffff','#f4a3c2','#7dffa1','#8fd3ff','#ffd6a5','#bdb2ff'];
function padNumber(name) {
  let digits = '';
  for (const ch of String(name)) if (ch >= '0' && ch <= '9') digits += ch;
  return Number(digits || '0');
}
function headingDeg(a, b) {
  const lat1 = a[0] * Math.PI / 180;
  const lat2 = b[0] * Math.PI / 180;
  const dLon = (b[1] - a[1]) * Math.PI / 180;
  const y = Math.sin(dLon) * Math.cos(lat2);
  const x = Math.cos(lat1) * Math.sin(lat2) - Math.sin(lat1) * Math.cos(lat2) * Math.cos(dLon);
  return (Math.atan2(y, x) * 180 / Math.PI + 360) % 360;
}
function metresBetween(a, b) {
  const mid = (a[0] + b[0]) * 0.5 * Math.PI / 180;
  const dy = (b[0] - a[0]) * 111320;
  const dx = (b[1] - a[1]) * 111320 * Math.cos(mid);
  return Math.hypot(dx, dy);
}
function turnDeg(left, right) {
  return Math.abs(((right - left + 540) % 360) - 180);
}
function nearPad(latlng) {
  for (const pad of PADS) {
    if (metresBetween(latlng, [pad.lat, pad.lon]) < 22) return true;
  }
  return false;
}
function pointAlong(latlngs, cum, start, dist) {
  for (let i = 1; i < cum.length; i++) {
    if (cum[i] + 1e-6 >= dist) {
      const span = cum[i] - cum[i - 1];
      const t = span > 0.5 ? (dist - cum[i - 1]) / span : 0;
      const a = latlngs[start + i - 1];
      const b = latlngs[start + i];
      return {
        at: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t],
        head: span >= 1 ? headingDeg(a, b) : null
      };
    }
  }
  return null;
}
function arrowSpots(latlngs) {
  const spots = [];
  const n = latlngs.length;
  if (n < 2) return spots;
  let start = 0;
  let runHead = null;
  function closeRun(end) {
    if (end <= start) return;
    let length = 0;
    const cum = [0];
    let head = null;
    for (let i = start + 1; i <= end; i++) {
      const step = metresBetween(latlngs[i - 1], latlngs[i]);
      length += step;
      cum.push(length);
      if (step >= 1) head = headingDeg(latlngs[i - 1], latlngs[i]);
    }
    if (length < 36 || head === null) return;
    const fractions = length >= 220 ? [0.32, 0.68] : [0.5];
    fractions.forEach((fraction) => {
      let spot = pointAlong(latlngs, cum, start, length * fraction);
      if (!spot || spot.head === null) return;
      if (nearPad(spot.at)) spot = pointAlong(latlngs, cum, start, length * 0.78);
      if (!spot || spot.head === null || nearPad(spot.at)) return;
      spots.push(spot);
    });
  }
  for (let i = 1; i < n; i++) {
    const step = metresBetween(latlngs[i - 1], latlngs[i]);
    if (step < 0.5) continue;
    const head = headingDeg(latlngs[i - 1], latlngs[i]);
    if (runHead === null) {
      runHead = head;
      continue;
    }
    if (turnDeg(runHead, head) > 28) {
      closeRun(i - 1);
      start = i - 1;
      runHead = head;
    }
  }
  closeRun(n - 1);
  return spots;
}
function arrowIcon(color, degrees, big) {
  const size = big ? 18 : 14;
  const html = '<div style="transform:rotate(' + degrees.toFixed(1) + 'deg)">'
    + '<svg viewBox="0 0 20 20" width="' + size + '" height="' + size + '" aria-hidden="true">'
    + '<polygon points="10,1.5 17.2,17.5 10,13.2 2.8,17.5" fill="' + color + '" stroke="#111" stroke-width="1.3" stroke-linejoin="round"/>'
    + '</svg></div>';
  return L.divIcon({
    className: 'fly-arrow',
    html: html,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2]
  });
}
const frameOpts = { paddingTopLeft: [320, 24], paddingBottomRight: [24, 24] };
const routes = [];
const buttons = [];
let selected = null;
const padRing = L.circleMarker([0, 0], { radius: 16, color: '#fff8e8', weight: 3, fill: false, interactive: false });
FLIGHTS.forEach((flight) => {
  const color = colors[(padNumber(flight.name) - 1) % colors.length];
  const latlngs = flight.points.map((row) => [row[0], row[1]]);
  const halo = L.polyline(latlngs, { color: '#111', weight: 5, opacity: 0.55 }).addTo(map);
  const line = L.polyline(latlngs, { color: color, weight: 3, opacity: 0.95 }).addTo(map);
  const arrows = arrowSpots(latlngs).map((spot) => {
    const marker = L.marker(spot.at, {
      icon: arrowIcon(color, spot.head, false),
      interactive: false,
      keyboard: false,
      zIndexOffset: 400
    }).addTo(map);
    marker._head = spot.head;
    return marker;
  });
  const route = { flight, halo, line, color, arrows };
  line.on('click', () => choose(routes.indexOf(route)));
  routes.push(route);
});
PADS.forEach((pad) => {
  const number = pad.n || padNumber(pad.name);
  const icon = L.divIcon({
    className: 'pad-num',
    html: '<span>' + number + '</span>',
    iconSize: [22, 22],
    iconAnchor: [11, 11]
  });
  L.marker([pad.lat, pad.lon], { icon: icon, zIndexOffset: 500 })
    .addTo(map)
    .bindTooltip(pad.name + ' ' + pad.z + ' m');
  bounds.push([pad.lat, pad.lon]);
});
const legend = document.getElementById('legend');
const totalMin = FLIGHTS.reduce((sum, flight) => sum + flight.minutes, 0);
const totalPhotos = FLIGHTS.reduce((sum, flight) => sum + flight.photos, 0);
let wholeHours = Math.floor(totalMin / 60);
let remainMin = Math.round(totalMin - wholeHours * 60);
if (remainMin === 60) { wholeHours += 1; remainMin = 0; }
legend.innerHTML = '<strong>Take off only from the numbered pad.</strong>'
  + '<p class="summary">' + FLIGHTS.length + ' flights · ' + totalPhotos + ' photos · about '
  + wholeHours + ' h ' + remainMin + ' min in the air.</p>'
  + '<p>Click a flight to see its route. Arrows point the way the aircraft flies, one on each straight run. Time is cruise at 5 m/s. The camera waits only when it arrives before 5 seconds since the last photo. A battery change is extra.</p>'
  + '<button type="button" class="show-all" id="show-all">Show all</button>';
let shownPad = '';
routes.forEach((route, index) => {
  if (route.flight.pad !== shownPad) {
    shownPad = route.flight.pad;
    const head = document.createElement('div');
    head.className = 'pad-head';
    const padMin = routes.filter((item) => item.flight.pad === shownPad)
      .reduce((sum, item) => sum + item.flight.minutes, 0);
    head.textContent = padNumber(shownPad) + '  ' + shownPad + ' · ' + padMin.toFixed(1) + ' min';
    legend.appendChild(head);
  }
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'flight';
  const flight = route.flight;
  button.innerHTML = '<i class="swatch" style="background:' + route.color + '"></i><span><b>'
    + flight.name + '</b> <small>from ' + flight.pad + '</small><em class="meta">'
    + flight.minutes.toFixed(1) + ' min · ' + flight.photos + ' photos · '
    + flight.waypoints + ' points · ' + flight.km + ' km · max ' + flight.max_m + ' m</em></span>';
  button.addEventListener('click', () => choose(index));
  legend.appendChild(button);
  buttons.push(button);
});
document.getElementById('show-all').addEventListener('click', () => choose(null));
function choose(index) {
  selected = selected === index ? null : index;
  routes.forEach((route, i) => {
    const on = selected === null || selected === i;
    route.halo.setStyle({ opacity: selected === i ? 0.9 : (selected === null ? 0.4 : 0.04), weight: selected === i ? 8 : 5 });
    route.line.setStyle({ opacity: on ? 1 : 0.08, weight: selected === i ? 5 : 2.5 });
    route.arrows.forEach((marker) => {
      marker.setOpacity(on ? 1 : 0);
      marker.setIcon(arrowIcon(route.color, marker._head, selected === i));
      marker.setZIndexOffset(selected === i ? 800 : 400);
    });
    buttons[i].classList.toggle('on', selected === i);
    buttons[i].classList.toggle('dim', selected !== null && selected !== i);
    if (selected === i) { route.halo.bringToFront(); route.line.bringToFront(); }
  });
  if (selected === null) {
    if (map.hasLayer(padRing)) map.removeLayer(padRing);
    frame();
    return;
  }
  const pad = PADS.find((item) => item.name === routes[selected].flight.pad);
  if (pad) {
    padRing.setLatLng([pad.lat, pad.lon]);
    if (!map.hasLayer(padRing)) padRing.addTo(map);
    padRing.bringToFront();
  }
  map.fitBounds(routes[selected].line.getBounds(), frameOpts);
}
function frame() {
  map.invalidateSize();
  if (bounds.length) map.fitBounds(bounds, frameOpts);
}
frame();
window.addEventListener('load', frame);
setTimeout(frame, 300);
</script></body></html>
"""
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(
        html.replace("__FLIGHTS__", json.dumps(payload))
        .replace("__PADS__", json.dumps(pad_payload))
        .replace("__AREA__", json.dumps(area))
        .replace("__TITLE__", safe_title)
        .replace("__LAT__", "%.6f" % center_lat)
        .replace("__LON__", "%.6f" % center_lon),
        encoding="utf-8",
    )
    print("map", page)


def _area_center(area):
    """Mean of the drawn-area coordinates, or a generic BC interior view."""
    lons = []
    lats = []

    def walk(coords):
        if not coords:
            return
        if isinstance(coords[0], (int, float)):
            lons.append(float(coords[0]))
            lats.append(float(coords[1]))
            return
        for item in coords:
            walk(item)

    for feature in area.get("features") or []:
        geometry = feature.get("geometry") or {}
        walk(geometry.get("coordinates"))
    if not lons:
        return 53.5, -127.0
    return sum(lats) / len(lats), sum(lons) / len(lons)


def install_fast_outside():
    from shapely.prepared import prep
    prepared = prep(PARCEL)

    def outside_m(_parcel, x, y):
        point = Point(x, y)
        if prepared.covers(point):
            return 0.0
        return float(PARCEL.distance(point))

    flight_check.outside_m = outside_m


def build():
    require_grid()
    install_fast_outside()
    towers.prepare(PARCEL, DEM, DEM_TF, DSM, DSM_TF)
    pads = load_pads()
    print("pads", len(pads), flush=True)
    pad_notes = []
    for pad in pads:
        inside = flight_check.outside_m(PARCEL, pad["x"], pad["y"])
        canopy = sample(DSM, DSM_TF, pad["x"], pad["y"])
        rise = None if canopy is None else canopy - pad["z"]
        print(
            f"  {pad['name']} z {pad['z']:.1f} page {pad['page_z']:.1f} "
            f"outside {inside:.1f} m canopy {None if rise is None else round(rise, 1)}",
            flush=True,
        )
        if rise is not None and rise > 4:
            pad_notes.append(
                f"{pad['name']} has about {rise:.0f} m of canopy on the pin. "
                f"The launch waypoint climbs to stay 30 m above it. "
                f"Confirm the spot is the flat area you meant before you fly it."
            )
    area = survey_area()
    spacing = AGL * 13.2 / 8.8 * (1 - 0.65)
    print("scanning direction", round(spacing, 1), flush=True)
    direction = find_optimal_direction(area, spacing)
    print("direction", round(direction, 1), "spacing", round(spacing, 1), flush=True)
    grid = generate_grid(
        area, altitude_m=AGL, shot_spacing_m=20.0, side_overlap=0.65,
        direction_deg=direction, margin_m=0.0,
        camera={"focal_length_mm": 8.8, "sensor_width_mm": 13.2, "sensor_height_mm": 8.8},
        densify_spacing=20.0,
    )
    print("grid", len(grid["waypoints"]), flush=True)
    water_z = water_mask_z()
    print("water below", None if water_z is None else round(water_z, 2), flush=True)
    photos = []
    reasons = {}
    for index, point in enumerate(grid["waypoints"]):
        photo, reason = plan_photo(point["longitude_deg"], point["latitude_deg"], index, pads, water_z)
        if photo is None:
            reasons[reason] = reasons.get(reason, 0) + 1
        else:
            photos.append(photo)
        if index and index % 500 == 0:
            print("  scored", index, flush=True)
    print("kept", len(photos), "left out", dict(sorted(reasons.items())), flush=True)
    by_pad = {pad["flight"]: [] for pad in pads}
    for photo in photos:
        by_pad[photo["pad"]].append(photo)
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.kmz"):
        old.unlink()
    written = []
    lines = []
    for pad in pads:
        group = by_pad[pad["flight"]]
        print(f"pack {pad['name']} photos {len(group)}", flush=True)
        if not group:
            lines.append(f"{pad['name']}: no legal photos from this pad.")
            continue
        stands = stands_for(pad)
        chunks, skipped = pack_pad(group, pad, stands)
        missions, skipped = consolidate(chunks, skipped, pad, stands)
        print(f"  flights {len(missions)} skipped {len(skipped)}", flush=True)
        letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        if len(missions) > len(letters):
            raise SystemExit(pad["name"] + " needs more than 26 batteries")
        for number, (path, stats) in enumerate(missions):
            letter = letters[number]
            label = f"PAD {pad['flight']}{letter}"
            filename = f"{FILE_PREFIX}pad{pad['flight']:02d}_{letter}.kmz"
            write_kmz(OUT / filename, path, label)
            report = flight_check.inspect_path(
                path, PARCEL, DEM, DEM_TF, DSM, DSM_TF, pad["z"], stands,
                fail_outside=False, los="photo",
            )
            if report["failures"]:
                raise SystemExit(filename + " failed: " + "; ".join(report["failures"][:6]))
            written.append({"label": label, "pad": pad, "path": path, "file": filename, "stats": stats})
            lines.append(
                f"{filename}: name {label}. Take off and land on {pad['name']} "
                f"({pad['lat']:.6f}, {pad['lon']:.6f}, ground {pad['z']:.1f} m). "
                f"{stats['points']} waypoints, {stats['photos']} photos, "
                f"max {report['max_h_m']} m above that pad, about {stats['minutes']} min, {stats['km']} km. "
                f"Furthest outside the drawn area: {report['max_outside_m']} m."
            )
        if skipped:
            lines.append(
                f"  {len(skipped)} photos assigned to {pad['name']} had no path that keeps 30 m above the trees under the pad cap."
            )
    note = flight_readme(written, reasons, pad_notes, lines, pads)
    (OUT / "README.txt").write_text(note, encoding="utf-8")
    write_map(written, pads)
    print("wrote", len(written), "to", OUT)


def flight_readme(written, reasons, pad_notes, lines, pads):
    reason_line = ", ".join(f"{name} {count}" for name, count in sorted(reasons.items())) or "none"
    text = general_readme(written, reason_line, pad_notes, lines)
    extra = towers.report(written, reasons, pads)
    if extra:
        text = text.rstrip() + "\n\n" + extra
        if not text.endswith("\n"):
            text += "\n"
    return text


def general_readme(written, reason_line, pad_notes, lines):
    return f"""{MAP_TITLE}

75% front overlap and 65% side overlap. Cruise is 5 m/s. The camera waits only
when it arrives before 5 seconds since the last photo. A battery change is extra.

The canopy file dsm_clip.tif is already in the survey folder. These plans use it
so each photo stays 30 m above the trees. The bare-earth file is dem_clip.tif.
Do not select the canopy file as the terrain DEM.

The photos stay in the drawn area. The aircraft may fly outside that line
between photos, around a corner or a tree. A margin stored beside the area
is only a hint for another tool. These routes do not use it.

The pads in takeoff_zones.geojson are the only launch and landing spots.
A photo is flown from the nearest pad that can keep 30 m above the trees and
stay under 120 m above that pad, and under 122 m above the ground. Each file
starts and ends on its pad. Take off from that pad. The heights are relative
to it. Taking off somewhere else makes them wrong. Return-to-home can stay on,
because the landing spot is the lift-off spot. Set it to 50 m, Preset.

Grid points left out before routing: {reason_line}.
Open water stays in. A lake or a shoreline is photographed at about 80 m above
the water when a pad can do that legally. cap means 30 m above the canopy would
be over 120 m above every pad, or over 122 m above the ground. crown means a
tree beside the photo is too close at the legal height.

{chr(10).join(pad_notes)}

{chr(10).join(lines)}

{len(written)} files. These files are not on the controller. The name inside
each file is PAD plus the pad number, then a letter when that pad has more
than one battery. The card title in DJI Fly changes only with the pencil.

Set the camera to 50 MP and 4:3. Stay in sight and under 122 m above the ground.
The RC 2 can be charged while it is in use.
"""


def sanitize_prefix(text):
    cleaned = "".join(ch for ch in str(text) if ch.isalnum())[:24]
    if not cleaned:
        cleaned = "Survey"
    return cleaned + "_"


def plan_survey(root, title, prefix):
    """Plan one survey folder. The field book calls this entry.

    survey_kind "area" in report.json uses the nadir grid. Anything else
    is a one-pad listing flight.
    """
    title = " ".join(str(title or "Survey").split()) or "Survey"
    if not title.lower().endswith("flights"):
        title = title + " flights"
    bind(root, title, sanitize_prefix(prefix or title), Path(root).resolve() / "flight-plan.html")
    report_path = Path(root) / "report.json"
    kind = ""
    if report_path.is_file():
        try:
            kind = str(json.loads(report_path.read_text(encoding="utf-8")).get("survey_kind") or "")
        except (OSError, json.JSONDecodeError):
            kind = ""
    if kind == "area":
        build()
        return
    import plan_listing
    plan_listing.build()


def main():
    parser = argparse.ArgumentParser(description="Plan flights for one survey folder.")
    parser.add_argument("--root", required=True)
    parser.add_argument("--title", default="Survey")
    parser.add_argument("--prefix", default="Survey")
    args = parser.parse_args()
    plan_survey(Path(args.root), args.title, args.prefix)


if __name__ == "__main__":
    main()
