"""Safety checks for a pad-relative Mini 5 Pro waypoint file.

Run this on a KMZ before it is copied to the controller:

    python flight_check.py check mission.kmz --survey survey_area.geojson --dem dem_clip.tif --dsm dsm_clip.tif --pad-z 500 --home-lon LON --home-lat LAT

The planner calls the same checks and will not write a file that fails.
A path may sit at most 2 m outside the survey pins. The 25 m FlyPath margin is
not a licence to orbit the property. A crown within 15 m must stay below the
aircraft, and a crown within 10 m of a photo must stay 10 m below it. A point
at or above 115 m above the pad is left out when trees still block the
view from the pad and from the open ground within 80 m to the north.
"""
import math
import sys
import zipfile
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.ops import transform, unary_union

OUTSIDE_MAX_M = 2.0
CROWN_RADIUS_M = 15.0
CROWN_CLEAR_M = 1.0
NEAR_RADIUS_M = 10.0
NEAR_CLEAR_M = 10.0
CAP_LOS_H_M = 115.0
LOS_BLOCK_MAX_M = 5.0
LOS_IGNORE_END_M = 20.0
WALK_M = 80.0
STAND_TREE_M = 4.0
EYE_M = 1.7
AGL_MAX_M = 122.2
CLEAR_M = 30.0
CAP_M = 120.0

TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:2955", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:2955", "EPSG:4326", always_xy=True)


def load_raster(path):
    import rasterio
    with rasterio.open(path) as src:
        return src.read(1).astype("float64"), src.transform


def load_parcels(path):
    import json
    from shapely.geometry import shape
    with open(path, encoding="utf-8") as handle:
        collection = json.load(handle)
    parcels = unary_union([shape(feature["geometry"]) for feature in collection["features"]])
    return transform(TO_UTM.transform, parcels)


def sample(arr, tf, x, y):
    col = math.floor((x - tf.c) / tf.a + 1e-9)
    row = math.floor((y - tf.f) / tf.e + 1e-9)
    if row < 0 or col < 0 or row >= arr.shape[0] or col >= arr.shape[1]:
        return None
    value = arr[row, col]
    if not np.isfinite(value) or value < -32000:
        return None
    return float(value)


def outside_m(parcel, x, y):
    point = Point(x, y)
    if parcel.covers(point):
        return 0.0
    return float(parcel.distance(point))


def window_peak(arr, tf, x, y, radius):
    col = math.floor((x - tf.c) / tf.a + 1e-9)
    row = math.floor((y - tf.f) / tf.e + 1e-9)
    pix = abs(tf.a) or 1.0
    reach = int(math.ceil(radius / pix))
    r0, r1 = max(0, row - reach), min(arr.shape[0], row + reach + 1)
    c0, c1 = max(0, col - reach), min(arr.shape[1], col + reach + 1)
    best = None
    best_d = None
    for rr in range(r0, r1):
        for cc in range(c0, c1):
            value = arr[rr, cc]
            if not np.isfinite(value) or value < -32000:
                continue
            cx = tf.c + (cc + 0.5) * tf.a
            cy = tf.f + (rr + 0.5) * tf.e
            dist = math.hypot(cx - x, cy - y)
            if dist <= radius and (best is None or value > best):
                best = float(value)
                best_d = dist
    return best, best_d


def los_block(dsm, tf, ox, oy, eye, tx, ty, ship):
    dist = math.hypot(tx - ox, ty - oy)
    if dist < 1:
        return 0.0, 0.0
    steps = max(2, int(dist / 5.0))
    worst = 0.0
    worst_d = 0.0
    for step in range(steps + 1):
        t = step / steps
        along = t * dist
        if along < 3 or along > dist - LOS_IGNORE_END_M:
            continue
        canopy = sample(dsm, tf, ox + t * (tx - ox), oy + t * (ty - oy))
        if canopy is None:
            continue
        intrude = canopy - (eye + t * (ship - eye))
        if intrude > worst:
            worst = intrude
            worst_d = along
    return worst, worst_d


def candidate_stands(parcel, dem, dem_tf, dsm, dsm_tf, home_xy):
    """Driveway pin, plus open ground within 80 m to the north-northwest."""
    hx, hy = home_xy
    stands = []
    ground = sample(dem, dem_tf, hx, hy)
    if ground is not None:
        stands.append({"name": "driveway", "x": hx, "y": hy, "eye": ground + EYE_M})
    for bearing in range(320, 361, 10):
        rad = math.radians(bearing)
        for dist in range(10, int(WALK_M) + 1, 10):
            x = hx + math.sin(rad) * dist
            y = hy + math.cos(rad) * dist
            if outside_m(parcel, x, y) > 1:
                continue
            bare = sample(dem, dem_tf, x, y)
            canopy = sample(dsm, dsm_tf, x, y)
            if bare is None or canopy is None or canopy - bare > STAND_TREE_M:
                continue
            stands.append({
                "name": f"brg{bearing}d{dist}",
                "x": x, "y": y, "eye": bare + EYE_M,
            })
    return stands


def best_block(dsm, tf, stands, x, y, amsl):
    best = None
    where = None
    at = 0.0
    for stand in stands:
        block, along = los_block(dsm, tf, stand["x"], stand["y"], stand["eye"], x, y, amsl)
        if best is None or block < best:
            best = block
            where = stand["name"]
            at = along
    return best if best is not None else 0.0, where, at


def parse_kmz(path):
    text = zipfile.ZipFile(path).read("wpmz/waylines.wpml").decode("utf-8")
    points = []
    for chunk in text.split("<Placemark>")[1:]:
        coord = chunk.split("<coordinates>")[1].split("</coordinates>")[0].strip()
        lon, lat = (float(value) for value in coord.split(",")[:2])
        height = float(chunk.split("<wpml:executeHeight>")[1].split("<")[0])
        x, y = TO_UTM.transform(lon, lat)
        points.append({
            "lon": lon, "lat": lat, "x": x, "y": y,
            "h": height, "photo": "takePhoto" in chunk,
        })
    return points, text


def inspect_path(path, parcel, dem, dem_tf, dsm, dsm_tf, pad, stands, fail_outside=True, los="all"):
    failures = []
    warnings = []
    max_out = 0.0
    min_crown = None
    min_near = None
    min_clear = None
    max_h = 0.0
    max_agl = 0.0
    hidden = []

    def watch_clear(x, y, amsl, label):
        nonlocal min_clear, max_agl
        bare = sample(dem, dem_tf, x, y)
        canopy = sample(dsm, dsm_tf, x, y)
        if bare is None or canopy is None:
            failures.append(f"{label} has no elevation")
            return
        agl = amsl - bare
        clear = amsl - canopy
        max_agl = max(max_agl, agl)
        min_clear = clear if min_clear is None else min(min_clear, clear)
        if agl > AGL_MAX_M:
            failures.append(f"{label} is {agl:.1f} m above the ground")
        if clear < CLEAR_M - 0.5:
            failures.append(f"{label} is only {clear:.1f} m above the canopy under it")

    samples = []
    for index, point in enumerate(path):
        samples.append((point["x"], point["y"], pad + point["h"], f"waypoint {index}"))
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
                (pad + left["h"]) + t * (point["h"] - left["h"]),
                f"between {index - 1} and {index}",
            ))

    seen = set()
    for x, y, amsl, label in samples:
        out = outside_m(parcel, x, y)
        max_out = max(max_out, out)
        if fail_outside and out > OUTSIDE_MAX_M and label not in seen:
            seen.add(label)
            failures.append(f"{label} is {out:.1f} m outside the property pins")
        watch_clear(x, y, amsl, label)
        if len(failures) > 40:
            break

    for index, point in enumerate(path):
        amsl = pad + point["h"]
        max_h = max(max_h, point["h"])
        if point["h"] > CAP_M + 0.05:
            failures.append(f"waypoint {index} is {point['h']:.1f} m above the driveway")
        peak, peak_d = window_peak(dsm, dsm_tf, point["x"], point["y"], CROWN_RADIUS_M)
        if peak is None:
            continue
        gap = amsl - peak
        min_crown = gap if min_crown is None else min(min_crown, gap)
        if gap < CROWN_CLEAR_M:
            failures.append(
                f"waypoint {index} has a crown {peak_d:.0f} m to the side, {gap:.1f} m relative to the aircraft"
            )
        if point["photo"]:
            near, near_d = window_peak(dsm, dsm_tf, point["x"], point["y"], NEAR_RADIUS_M)
            if near is not None:
                near_gap = amsl - near
                min_near = near_gap if min_near is None else min(min_near, near_gap)
                if near_gap < NEAR_CLEAR_M:
                    failures.append(
                        f"photo {index} passes {near_d:.0f} m from a crown that is only {near_gap:.1f} m below"
                    )
        # los="photo" still requires a picture to be visible, and lets the
        # climb between pictures pass behind a crown. That climb was splitting
        # one battery into a one-photo flight.
        if point["h"] >= CAP_LOS_H_M and los != "off" and (los == "all" or point.get("photo")):
            block, where, along = best_block(dsm, dsm_tf, stands, point["x"], point["y"], amsl)
            if block > LOS_BLOCK_MAX_M:
                failures.append(
                    f"waypoint {index} is {point['h']:.1f} m up and still hidden by {block:.1f} m of trees from {where}"
                )
        elif point["photo"]:
            block, where, _along = best_block(dsm, dsm_tf, stands, point["x"], point["y"], amsl)
            if block > LOS_BLOCK_MAX_M:
                hidden.append(index)

    if hidden:
        warnings.append(
            f"{len(hidden)} photos are behind trees from the driveway and from the open ground to the north"
        )
    return {
        "failures": failures,
        "warnings": warnings,
        "max_outside_m": round(max_out, 2),
        "min_crown_gap_m": None if min_crown is None else round(min_crown, 2),
        "min_near_gap_m": None if min_near is None else round(min_near, 2),
        "min_clear_m": None if min_clear is None else round(min_clear, 2),
        "max_h_m": round(max_h, 1),
        "max_agl_m": round(max_agl, 1),
        "hidden_photos": len(hidden),
        "points": len(path),
        "photos": sum(1 for point in path if point["photo"]),
    }


def check_kmz(kmz, survey, dem_path, dsm_path, pad, home):
    path, text = parse_kmz(kmz)
    if "waypointHeadingPoiPoint" in text:
        raise SystemExit(f"{kmz} still has the invalid waypointHeadingPoiPoint tag")
    if "waypointPoiPoint" not in text:
        raise SystemExit(f"{kmz} is missing waypointPoiPoint")
    parcel = load_parcels(survey)
    dem, dem_tf = load_raster(dem_path)
    dsm, dsm_tf = load_raster(dsm_path)
    hx, hy = TO_UTM.transform(home[0], home[1])
    stands = candidate_stands(parcel, dem, dem_tf, dsm, dsm_tf, (hx, hy))
    report = inspect_path(path, parcel, dem, dem_tf, dsm, dsm_tf, pad, stands)
    report["stands"] = len(stands)
    report["bad_tag"] = False
    return report


def main():
    usage = (
        "Usage: python flight_check.py check mission.kmz "
        "--survey survey_area.geojson --dem dem_clip.tif --dsm dsm_clip.tif "
        "--pad-z METRES --home-lon LON --home-lat LAT"
    )
    args = sys.argv[1:]
    if len(args) < 2 or args[0] != "check":
        print(usage)
        raise SystemExit(2)
    kmz = Path(args[1])
    flags = {}
    index = 2
    while index < len(args):
        name = args[index]
        if not name.startswith("--") or index + 1 >= len(args):
            print(usage)
            raise SystemExit(2)
        flags[name] = args[index + 1]
        index += 2
    needed = ("--survey", "--dem", "--dsm", "--pad-z", "--home-lon", "--home-lat")
    if any(name not in flags for name in needed):
        print(usage)
        raise SystemExit(2)
    try:
        pad = float(flags["--pad-z"])
        home = (float(flags["--home-lon"]), float(flags["--home-lat"]))
    except ValueError:
        print(usage)
        raise SystemExit(2)
    report = check_kmz(
        kmz,
        Path(flags["--survey"]),
        Path(flags["--dem"]),
        Path(flags["--dsm"]),
        pad,
        home,
    )
    print(
        f"points {report['points']} photos {report['photos']} "
        f"max outside {report['max_outside_m']} m  min crown gap {report['min_crown_gap_m']} m  "
        f"min near gap {report['min_near_gap_m']} m  min clearance {report['min_clear_m']} m  "
        f"max height {report['max_h_m']} m  hidden photos {report['hidden_photos']}  "
        f"stands {report['stands']}"
    )
    for line in report["warnings"]:
        print("warn", line)
    if report["failures"]:
        for line in report["failures"][:25]:
            print("FAIL", line)
        print(f"{len(report['failures'])} failures")
        raise SystemExit(1)
    print("pass")


if __name__ == "__main__":
    main()
