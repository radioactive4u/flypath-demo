"""Listing flight for one property.

One pad, an oblique ring, and a nadir grounds grid only when the lot is
over about 1 ha or the survey's report asks for it. Stops without writing
when the result would be more than four flight files or 60 minutes.

plan_kaslo.build() stays the nadir grid for a drawn area. The field book
reaches this file only through plan_survey().
"""
import json
import math
from pathlib import Path

import flight_check
import plan_kaslo as pk
import towers
from shapely.geometry import Point, shape
from shapely.ops import transform, unary_union

PROPERTY_GAP_M = 30.0
HECTARE_M2 = 10000.0
MAX_FILES = 4
MAX_SECONDS = 60 * 60
OBLIQUE_PITCH = -50.0
RING_RADII = (60.0, 48.0, 36.0, 27.0, 18.0)
TAG_NAMES = {
    "front": "Front",
    "back": "Back",
    "water": "Water edge",
    "approach": "Approach",
    "top": "Top-down",
}


def refuse_listing_size(files, seconds, nadir):
    """Stop a property that is past the parcel product. Four files or 60 minutes is still in."""
    if files <= MAX_FILES and seconds <= MAX_SECONDS:
        return
    minutes = round(float(seconds) / 60.0, 1)
    extra = ""
    if nadir:
        extra = " Turn the grounds grid off and plan again if the oblique ring alone is the job."
    raise SystemExit(
        "This property needs %d flight files and about %s minutes. "
        "The parcel product stops at 4 files or 60 minutes.%s Nothing was written."
        % (files, minutes, extra)
    )


def property_parts():
    path = pk.ROOT / "survey_area.geojson"
    try:
        collection = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit("The property outline could not be read. Nothing was written.") from exc
    features = collection.get("features") or []
    if not features:
        raise SystemExit("The survey area is empty. Nothing was written.")
    geoms = []
    for feature in features:
        geometry = feature.get("geometry") if isinstance(feature, dict) else None
        try:
            geom = shape(geometry)
        except Exception as exc:
            raise SystemExit("The property outline could not be read. Nothing was written.") from exc
        if geom.is_empty:
            raise SystemExit("The property outline is empty. Nothing was written.")
        geoms.append(transform(pk.TO_UTM.transform, geom))
    return geoms


def assert_connected(geoms):
    count = len(geoms)
    parent = list(range(count))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for left in range(count):
        for right in range(left + 1, count):
            try:
                gap = geoms[left].distance(geoms[right])
            except Exception as exc:
                raise SystemExit("The property outline could not be measured. Nothing was written.") from exc
            if gap <= PROPERTY_GAP_M:
                a, b = find(left), find(right)
                if a != b:
                    parent[b] = a
    if len({find(index) for index in range(count)}) > 1:
        raise SystemExit(
            "A lot sits more than 30 m from the rest of this property. "
            "That is a second order. Clear it and plan the connected lots. Nothing was written."
        )


def property_geometry():
    geoms = property_parts()
    assert_connected(geoms)
    return unary_union(geoms)


def wants_nadir(area_m2):
    report = pk.ROOT / "report.json"
    if report.is_file():
        try:
            data = json.loads(report.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
        listing = data.get("listing") if isinstance(data, dict) else None
        if isinstance(listing, dict) and "nadir" in listing:
            return bool(listing["nadir"])
    return float(area_m2) > HECTARE_M2


def heading_toward(x, y, cx, cy):
    return math.degrees(math.atan2(cx - x, cy - y))


def ang_dist(left, right):
    delta = (left - right) % 360.0
    return min(delta, 360.0 - delta)


def legal_at(lon, lat, pad, pitch, heading, src, tag=None, shift=True):
    """One photo from this pad, or None when the canopy rules refuse it."""
    x, y = pk.TO_UTM.transform(lon, lat)
    if shift:
        hit = towers.over(x, y)
        if hit is not None:
            for nx, ny in towers.shift_candidates(hit, x, y):
                nlon, nlat = pk.TO_LL.transform(nx, ny)
                photo = legal_at(nlon, nlat, pad, pitch, heading, src, tag=tag, shift=False)
                if photo is not None:
                    photo["off_tower"] = towers.short_name(hit)
                    return photo
            return None
    if towers.over(x, y) is not None:
        return None
    if flight_check.outside_m(pk.PARCEL, x, y) > 1.0:
        return None
    bare = pk.sample(pk.DEM, pk.DEM_TF, x, y)
    canopy = pk.sample(pk.DSM, pk.DSM_TF, x, y)
    if bare is None or canopy is None:
        return None
    peak, _dist = flight_check.window_peak(pk.DSM, pk.DSM_TF, x, y, flight_check.CROWN_RADIUS_M)
    near, _near = flight_check.window_peak(pk.DSM, pk.DSM_TF, x, y, flight_check.NEAR_RADIUS_M)
    peak, near = towers.raise_windows(x, y, peak, near)
    floor = canopy + pk.CLEAR
    if floor > pad["z"] + pk.CAP + 0.05:
        return None
    amsl = max(bare + pk.AGL, floor)
    if amsl > pad["z"] + pk.CAP:
        amsl = floor
    if amsl - bare > 122.2:
        return None
    height = pk.hx_of(amsl, pad["z"])
    if height > pk.CAP or height <= 2 or pad["z"] + height < floor - 0.05:
        return None
    if peak is not None and pad["z"] + height - peak < flight_check.CROWN_CLEAR_M:
        return None
    if near is not None and pad["z"] + height - near < flight_check.NEAR_CLEAR_M:
        return None
    photo = {
        "lon": lon, "lat": lat, "x": x, "y": y,
        "h": height, "amsl": pad["z"] + height, "photo": True, "src": src,
        "pad": pad["flight"], "pitch": pitch,
    }
    if heading is not None:
        photo["heading"] = heading
    if tag:
        photo["tag"] = tag
    return photo


def cluster_points(xs, ys, hag, link_m, cell_area):
    count = len(xs)
    parent = list(range(count))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    bins = {}
    keys = []
    for index in range(count):
        key = (math.floor(float(xs[index]) / link_m), math.floor(float(ys[index]) / link_m))
        keys.append(key)
        bins.setdefault(key, []).append(index)
    link2 = link_m * link_m
    for index in range(count):
        gx, gy = keys[index]
        x = float(xs[index])
        y = float(ys[index])
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for other in bins.get((gx + dx, gy + dy), ()):
                    if other <= index:
                        continue
                    if (float(xs[other]) - x) ** 2 + (float(ys[other]) - y) ** 2 <= link2:
                        a, b = find(index), find(other)
                        if a != b:
                            parent[b] = a
    groups = {}
    for index in range(count):
        groups.setdefault(find(index), []).append(index)
    found = []
    for members in groups.values():
        if len(members) < 4:
            continue
        found.append({
            "x": sum(float(xs[index]) for index in members) / len(members),
            "y": sum(float(ys[index]) for index in members) / len(members),
            "hag": sum(float(hag[index]) for index in members) / len(members),
            "area": len(members) * cell_area,
        })
    return found


def structure_targets():
    """Compact blobs between 3 m and 18 m above the ground. A forest is too large to keep."""
    import numpy as np
    from shapely import contains_xy

    step = 3
    rows = np.arange(0, pk.DEM.shape[0], step)
    cols = np.arange(0, pk.DEM.shape[1], step)
    rr, cc = np.meshgrid(rows, cols, indexing="ij")
    bare = pk.DEM[rr, cc]
    canopy = pk.DSM[rr, cc]
    hag = canopy - bare
    chosen = (bare > -32000) & (canopy > -32000) & (hag >= 3.0) & (hag <= 18.0)
    if not chosen.any():
        return []
    xs = pk.DEM_TF.c + (cc + 0.5) * pk.DEM_TF.a
    ys = pk.DEM_TF.f + (rr + 0.5) * pk.DEM_TF.e
    px = xs[chosen]
    py = ys[chosen]
    ph = hag[chosen]
    inside = contains_xy(pk.PARCEL, px, py)
    if not inside.any():
        return []
    cell = step * abs(float(pk.DEM_TF.a))
    groups = cluster_points(px[inside], py[inside], ph[inside], step * 1.6, cell * cell)
    kept = [group for group in groups if 40.0 <= group["area"] <= 1800.0]
    kept.sort(key=lambda group: group["area"], reverse=True)
    picked = []
    for group in kept:
        if any(math.hypot(group["x"] - other["x"], group["y"] - other["y"]) < 25 for other in picked):
            continue
        picked.append(group)
        if len(picked) >= 2:
            break
    return picked


def ring_candidates(cx, cy, pad):
    best = []
    for radius in RING_RADII:
        count = max(8, min(24, int(round(2 * math.pi * radius / 15.0))))
        photos = []
        for index in range(count):
            bearing = 360.0 * index / count
            rad = math.radians(bearing)
            x = cx + math.sin(rad) * radius
            y = cy + math.cos(rad) * radius
            lon, lat = pk.TO_LL.transform(x, y)
            photo = legal_at(
                lon, lat, pad, OBLIQUE_PITCH,
                heading_toward(x, y, cx, cy),
                "ring-%d-%d" % (int(radius), index),
            )
            if photo is None:
                continue
            photo["bearing"] = bearing
            photos.append(photo)
        if len(photos) > len(best):
            best = photos
        if len(photos) >= max(6, count - 2):
            break
    return best


def tag_and_order(photos, pad, cx, cy):
    if not photos:
        return photos
    pad_bearing = heading_toward(pad["x"], pad["y"], cx, cy) % 360.0
    # heading_toward(pad, center) is the direction from the pad toward the subject,
    # which is the opposite of the bearing of the pad as seen from the subject.
    seen = (pad_bearing + 180.0) % 360.0
    front = min(photos, key=lambda photo: ang_dist(photo["bearing"], seen))
    front["tag"] = "front"
    back = min(photos, key=lambda photo: ang_dist(photo["bearing"], (seen + 180.0) % 360.0))
    if back is not front and "tag" not in back:
        back["tag"] = "back"
    start = front["bearing"]
    photos.sort(key=lambda photo: (photo["bearing"] - start) % 360.0)
    return photos


def approach_photo(pad, cx, cy, photos):
    x = pad["x"] + (cx - pad["x"]) * 0.45
    y = pad["y"] + (cy - pad["y"]) * 0.45
    if any(math.hypot(x - photo["x"], y - photo["y"]) < 12 for photo in photos):
        return None
    if math.hypot(x - pad["x"], y - pad["y"]) < 12:
        return None
    lon, lat = pk.TO_LL.transform(x, y)
    return legal_at(
        lon, lat, pad, OBLIQUE_PITCH,
        heading_toward(x, y, cx, cy),
        "approach", tag="approach",
    )


def move_inland(point, center, distance):
    dx = center.x - point.x
    dy = center.y - point.y
    norm = math.hypot(dx, dy)
    if norm < 1:
        return None
    for scale in (1.0, 0.7, 0.4, 0.2):
        trial = Point(point.x + dx / norm * distance * scale, point.y + dy / norm * distance * scale)
        if pk.PARCEL.covers(trial):
            return trial
    return None


def is_water_cell(x, y, level):
    bare = pk.sample(pk.DEM, pk.DEM_TF, x, y)
    canopy = pk.sample(pk.DSM, pk.DSM_TF, x, y)
    if bare is None or canopy is None:
        return False
    return abs(bare - level) <= 0.6 and (canopy - bare) <= 1.2


def shoreline_photos(pad, existing):
    """Frames looking at a low flat surface. A lot that is all one height has none."""
    import numpy as np
    from shapely import contains_xy

    step = 4
    rows = np.arange(0, pk.DEM.shape[0], step)
    cols = np.arange(0, pk.DEM.shape[1], step)
    rr, cc = np.meshgrid(rows, cols, indexing="ij")
    bare = pk.DEM[rr, cc]
    canopy = pk.DSM[rr, cc]
    valid = (bare > -32000) & (canopy > -32000)
    if not valid.any():
        return []
    xs = pk.DEM_TF.c + (cc + 0.5) * pk.DEM_TF.a
    ys = pk.DEM_TF.f + (rr + 0.5) * pk.DEM_TF.e
    inside = contains_xy(pk.PARCEL, xs[valid], ys[valid])
    if int(inside.sum()) < 8:
        return []
    bare_in = bare[valid][inside]
    hag_in = (canopy - bare)[valid][inside]
    flat = hag_in <= 1.2
    if int(flat.sum()) < 4:
        return []
    median = float(np.median(bare_in))
    floor = float(np.min(bare_in[flat]))
    if median - floor < 1.2:
        return []
    level = floor
    geom = pk.PARCEL
    rings = [geom.exterior] if geom.geom_type == "Polygon" else [part.exterior for part in geom.geoms]
    center = geom.representative_point()
    hits = []
    for ring in rings:
        length = float(ring.length)
        if length < 24:
            continue
        dist = 0.0
        while dist < length:
            point = ring.interpolate(dist)
            inland = move_inland(point, center, 6.0)
            if inland is not None and is_water_cell(inland.x, inland.y, level):
                hits.append(point)
            dist += 12.0
    photos = []
    for boundary in hits:
        inland = move_inland(boundary, center, 12.0)
        if inland is None:
            continue
        if any(math.hypot(inland.x - photo["x"], inland.y - photo["y"]) < 8 for photo in existing + photos):
            continue
        lon, lat = pk.TO_LL.transform(inland.x, inland.y)
        photo = legal_at(
            lon, lat, pad, OBLIQUE_PITCH,
            heading_toward(inland.x, inland.y, boundary.x, boundary.y),
            "water", tag="water",
        )
        if photo:
            photos.append(photo)
        if len(photos) >= 4:
            break
    return photos


def fallback_ring(pad):
    """A ring on the title that holds the pad, when the structure sits across a lane."""
    part = pk.PARCEL
    if pk.PARCEL.geom_type == "MultiPolygon":
        point = Point(pad["x"], pad["y"])
        for piece in pk.PARCEL.geoms:
            if piece.distance(point) <= 1.0:
                part = piece
                break
    center = part.representative_point()
    photos = tag_and_order(ring_candidates(center.x, center.y, pad), pad, center.x, center.y)
    approach = approach_photo(pad, center.x, center.y, photos)
    if approach:
        photos = [approach] + photos
    top = top_photo(center.x, center.y, pad)
    if top:
        photos.append(top)
    return photos


def top_photo(cx, cy, pad):
    for scale in (0.0, 0.15, 0.3):
        x = cx + (pad["x"] - cx) * scale
        y = cy + (pad["y"] - cy) * scale
        lon, lat = pk.TO_LL.transform(x, y)
        photo = legal_at(lon, lat, pad, -90.0, None, "top", tag="top")
        if photo:
            return photo
    return None


def oblique_photos(pad):
    notes = []
    targets = structure_targets()
    if targets:
        cx, cy = targets[0]["x"], targets[0]["y"]
        notes.append(
            "The oblique ring looks at a structure about %.0f m above the ground, covering about %.0f m2."
            % (targets[0]["hag"], targets[0]["area"])
        )
        if len(targets) > 1:
            notes.append(
                "Another structure is on the property. This flight rings the larger one."
            )
    else:
        point = pk.PARCEL.representative_point()
        cx, cy = point.x, point.y
        notes.append(
            "No separate structure stood out of the canopy. The ring is around the middle of the property."
        )
    photos = ring_candidates(cx, cy, pad)
    if len(photos) < 4:
        point = pk.PARCEL.representative_point()
        alt_x, alt_y = point.x, point.y
        if math.hypot(alt_x - cx, alt_y - cy) > 5:
            alt = ring_candidates(alt_x, alt_y, pad)
            if len(alt) > len(photos):
                photos = alt
                cx, cy = alt_x, alt_y
                notes.append("The first ring did not fit. The ring uses the middle of the lot.")
    photos = tag_and_order(photos, pad, cx, cy)
    approach = approach_photo(pad, cx, cy, photos)
    if approach:
        photos = [approach] + photos
    water = shoreline_photos(pad, photos)
    if water:
        photos.extend(water)
        notes.append(
            "%d water-edge frames look toward the low flat ground. Open water stays in the plan."
            % len(water)
        )
    top = top_photo(cx, cy, pad)
    if top:
        photos.append(top)
    else:
        notes.append("No legal top-down photo cleared the trees over the middle of the property.")
    return photos, notes


def grid_area(geom_utm):
    wgs = transform(pk.TO_LL.transform, geom_utm)

    def part_of(poly):
        exterior = list(poly.exterior.coords)
        if len(exterior) > 1 and exterior[0] == exterior[-1]:
            exterior = exterior[:-1]
        holes = []
        for hole in poly.interiors:
            coords = list(hole.coords)
            if len(coords) > 1 and coords[0] == coords[-1]:
                coords = coords[:-1]
            holes.append([
                {"longitude_deg": lon, "latitude_deg": lat} for lon, lat in coords
            ])
        return {
            "exterior": [
                {"longitude_deg": lon, "latitude_deg": lat} for lon, lat in exterior
            ],
            "holes": holes,
        }

    if wgs.geom_type == "Polygon":
        return part_of(wgs)
    if wgs.geom_type == "MultiPolygon":
        return {"parts": [part_of(poly) for poly in wgs.geoms]}
    raise SystemExit("The property outline is not a polygon. Nothing was written.")


def grounds_photos(pad, geom):
    pk.require_grid()
    from flypath_engine.grid import GridCapacityError

    area = grid_area(geom)
    spacing = pk.AGL * 13.2 / 8.8 * (1 - 0.65)
    try:
        direction = pk.find_optimal_direction(area, spacing)
        grid = pk.generate_grid(
            area, altitude_m=pk.AGL, shot_spacing_m=20.0, side_overlap=0.65,
            direction_deg=direction, margin_m=0.0,
            camera={"focal_length_mm": 8.8, "sensor_width_mm": 13.2, "sensor_height_mm": 8.8},
            densify_spacing=20.0,
        )
    except GridCapacityError as exc:
        raise SystemExit(
            "The grounds grid is past the parcel product. "
            "Turn the grounds grid off and plan again if the oblique ring alone is the job. "
            "Nothing was written."
        ) from exc
    except ValueError as exc:
        raise SystemExit(
            "The grounds grid could not be drawn for this outline. "
            "Turn the grounds grid off and plan again if the oblique ring alone is the job. "
            "Nothing was written."
        ) from exc
    photos = []
    reasons = {}
    for index, point in enumerate(grid["waypoints"]):
        photo, reason = pk.plan_photo(
            point["longitude_deg"], point["latitude_deg"], index, [pad], None
        )
        if photo is None:
            reasons[reason] = reasons.get(reason, 0) + 1
        else:
            photos.append(photo)
    return photos, reasons


def pack_photos(photos, pad):
    if not photos:
        return [], []
    stands = pk.stands_for(pad)
    chunks, skipped = pk.pack_pad(photos, pad, stands)
    missions, skipped = pk.consolidate(chunks, skipped, pad, stands)
    return missions, skipped


def tag_lines_for(label, path):
    lines = []
    for index, point in enumerate(path):
        tag = point.get("tag")
        if not tag:
            continue
        lines.append("%s waypoint %d: %s" % (label, index, TAG_NAMES.get(tag, tag)))
    return lines


def write_missions(pad, missions, kinds):
    pk.OUT.mkdir(exist_ok=True)
    for old in pk.OUT.glob("*.kmz"):
        old.unlink()
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    written = []
    lines = []
    tags = []
    paths = []
    stands = pk.stands_for(pad)
    try:
        for index, ((path, stats), kind) in enumerate(zip(missions, kinds)):
            if index >= len(letters):
                raise SystemExit("This pad needs more than 26 flights. Nothing was written.")
            letter = letters[index]
            label = "PAD %s%s" % (pad["flight"], letter)
            filename = "%spad%02d_%s.kmz" % (pk.FILE_PREFIX, pad["flight"], letter)
            dest = pk.OUT / filename
            pk.write_kmz(dest, path, label)
            paths.append(dest)
            report = flight_check.inspect_path(
                path, pk.PARCEL, pk.DEM, pk.DEM_TF, pk.DSM, pk.DSM_TF, pad["z"], stands
            )
            if report["failures"]:
                raise SystemExit(filename + " failed: " + "; ".join(report["failures"][:6]))
            written.append({
                "label": label, "pad": pad, "path": path, "file": filename,
                "stats": stats, "kind": kind,
            })
            lines.append(
                "%s: %s. Name %s. Take off and land on %s "
                "(%.6f, %.6f, ground %.1f m). "
                "%d waypoints, %d photos, max %s m above that pad, about %s min, %s km. "
                "Furthest outside the drawn area: %s m."
                % (
                    filename, kind, label, pad["name"],
                    pad["lat"], pad["lon"], pad["z"],
                    stats["points"], stats["photos"], report["max_h_m"],
                    stats["minutes"], stats["km"], report["max_outside_m"],
                )
            )
            tags.extend(tag_lines_for(label, path))
    except BaseException:
        for dest in paths:
            if dest.exists():
                dest.unlink()
        raise
    return written, lines, tags


def listing_readme(pad, notes, lines, extras):
    extra = ""
    if extras:
        extra = (
            "This listing uses %s only. Left unused: %s.\n\n"
            % (pad["name"], ", ".join(extras))
        )
    return """%s

Listing flight. One pad. The oblique ring is gimbal about -50 degrees, and the
aircraft turns to face the subject. A top-down of the buildings is gimbal -90
when a legal photo exists. The grounds grid is the same nadir pass as a mapping
flight, and it is included only when the lot is over about 1 ha or the survey
asked for it.

The canopy file dsm_clip.tif is already in the survey folder. These plans use it
so each photo stays 30 m above the trees. The bare-earth file is dem_clip.tif.
Do not select the canopy file as the terrain DEM.

Take off and land on %s. The heights are relative to that spot. Taking off
somewhere else makes them wrong. Return-to-home can stay on. Set it to 50 m,
Preset. Stay in sight and under 122 m above the ground. The RC 2 can be charged
while it is in use.

Cruise is 5 m/s. The camera waits only when it arrives before 5 seconds since
the last photo. The opening three seconds tip the gimbal. A battery change is
extra. Open water stays in.

%s%s
%s

%d files. These files are not on the controller. The name inside each file is
PAD plus the pad number and a letter. The card title in DJI Fly changes only
with the pencil. SHOT-CARD.txt names the stills. Set the camera to 50 MP and 4:3.
Twilight and a hand-flown hero pass are optional pilot work. They are not extra files.
""" % (
        pk.MAP_TITLE,
        pad["name"],
        extra,
        "\n".join(notes),
        "\n".join(lines),
        len(lines),
    )


def shot_card(pad, written, tags):
    kinds = "\n".join(
        "%s: %s. Name %s. %s min, %d photos."
        % (item["file"], item["kind"], item["label"], item["stats"]["minutes"], item["stats"]["photos"])
        for item in written
    )
    frames = "\n".join(tags) if tags else "No frame carried a stills tag. Use the oblique photos."
    return """%s shot card

Camera on the controller: 50 MP, 4:3. The file does not set this.

Take off and land on %s (%.6f, %.6f, ground %.1f m). Heights are relative to
that spot. Set return-to-home to 50 m, Preset. Stay in sight and under 122 m
above the ground.

Oblique frames are gimbal about -50 degrees, looking at the subject. A top-down
is gimbal -90. A grounds file is gimbal -90 over the lot. Waypoint numbers
start at 0, matching the file.

%s

Stills:
%s

Twilight and a hand-flown hero pass are optional. They are not in these files.
A battery change is extra. Time is cruise at 5 m/s. The camera waits only when
it arrives before 5 seconds since the last photo.
""" % (
        pk.MAP_TITLE,
        pad["name"], pad["lat"], pad["lon"], pad["z"],
        kinds,
        frames,
    )


def build():
    """Write the listing kit for the survey plan_kaslo.bind() just opened."""
    pk.install_fast_outside()
    towers.prepare(pk.PARCEL, pk.DEM, pk.DEM_TF, pk.DSM, pk.DSM_TF)
    pads = pk.load_pads()
    if not pads:
        raise SystemExit("Mark a pad the aircraft may lift off from. Nothing was written.")
    pad = pads[0]
    extras = [other["name"] for other in pads[1:]]
    print("listing pad", pad["name"], "unused", extras, flush=True)
    geom = property_geometry()
    area_m2 = float(geom.area)
    nadir = wants_nadir(area_m2)
    print("listing area m2", round(area_m2, 1), "grounds", nadir, flush=True)
    photos, notes = oblique_photos(pad)
    print("oblique photos", len(photos), flush=True)
    oblique, skipped = pack_photos(photos, pad)

    def kept_photos(missions):
        return sum(stats["photos"] for _path, stats in missions)

    if photos and kept_photos(oblique) < 4:
        notes.append(
            "The structure ring cannot be reached from the pad without leaving the property."
        )
        alt_photos = fallback_ring(pad)
        print("fallback photos", len(alt_photos), flush=True)
        alt, alt_skipped = pack_photos(alt_photos, pad)
        if kept_photos(alt) > kept_photos(oblique):
            photos, oblique, skipped = alt_photos, alt, alt_skipped
    if photos and not oblique:
        raise SystemExit(
            "No legal listing path stays inside this property under the canopy rules. "
            "Nothing was written."
        )
    if skipped:
        notes.append("%d oblique photos had no path that stays inside the property." % len(skipped))
    reasons = {}
    grounds = []
    if nadir:
        grid_photos, reasons = grounds_photos(pad, geom)
        print("grounds photos", len(grid_photos), "left out", dict(sorted(reasons.items())), flush=True)
        if grid_photos:
            grounds, ground_skipped = pack_photos(grid_photos, pad)
            if ground_skipped:
                notes.append(
                    "%d grounds photos had no path that stays inside the property."
                    % len(ground_skipped)
                )
        else:
            notes.append("The grounds grid had no legal photos. The oblique ring is the flight.")
        reason_line = ", ".join("%s %d" % (name, count) for name, count in sorted(reasons.items()))
        if reason_line:
            notes.append("Grounds points left out before routing: " + reason_line + ".")
    missions = oblique + grounds
    if not missions:
        raise SystemExit(
            "No legal listing path stays inside this property under the canopy rules. "
            "Nothing was written."
        )
    kinds = (["oblique ring"] * len(oblique)) + (["grounds grid"] * len(grounds))
    seconds = sum(stats["seconds"] for _path, stats in missions)
    refuse_listing_size(len(missions), seconds, nadir)
    written, lines, tags = write_missions(pad, missions, kinds)
    note = listing_readme(pad, notes, lines, extras)
    card = shot_card(pad, written, tags)
    extra = towers.report(written, reasons, [pad])
    if extra:
        note = note.rstrip() + "\n\n" + extra
        card = card.rstrip() + "\n\n" + extra
        if not note.endswith("\n"):
            note += "\n"
        if not card.endswith("\n"):
            card += "\n"
    (pk.OUT / "README.txt").write_text(note, encoding="utf-8")
    (pk.OUT / "SHOT-CARD.txt").write_text(card, encoding="utf-8")
    pk.write_map(written, [pad])
    print("wrote", len(written), "to", pk.OUT, flush=True)
