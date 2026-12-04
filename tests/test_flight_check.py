"""Safety-rule tests for flight_check.py.

Grids are north-up 1 m cells. A cell's centre is the affine pixel centre, and
the value written into a cell is checked with flight_check.sample before a
higher-level test relies on it.
"""
import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import box
from shapely.ops import unary_union

import flight_check

# Synthetic point in UTM zone 11. Not a survey site.
HOME = (-117.0, 50.0)
WAYPOINT = (100.5, 100.5)
STAND = (100.5, 40.5)
SPIKE = (100.5, 70.5)


class GeoTransform:
    """North-up transform exposing the a/c/e/f fields the sampler reads."""

    def __init__(self, origin_x, origin_y, width, height, pixel=1.0):
        self.a = pixel
        self.b = 0.0
        self.c = float(origin_x)
        self.d = 0.0
        self.e = -pixel
        self.f = float(origin_y + height * pixel)


def make_grid(width, height, fill, origin=(0.0, 0.0)):
    transform = GeoTransform(origin[0], origin[1], width, height)
    array = np.full((height, width), fill, dtype="float64")
    return array, transform


def centre(transform, row, col):
    x = transform.c + (col + 0.5) * transform.a
    y = transform.f + (row + 0.5) * transform.e
    return x, y


def paint(array, transform, x, y, value):
    col = math.floor((x - transform.c) / transform.a + 1e-9)
    row = math.floor((y - transform.f) / transform.e + 1e-9)
    array[row, col] = value
    found = flight_check.sample(array, transform, x, y)
    if np.isfinite(value) and value >= -32000:
        assert found == pytest.approx(value)
    else:
        assert found is None


def lot(ground=100.0, canopy=102.0, size=220):
    """Flat parcel with a clear canopy and one stand 60 m south of the pad."""
    dem, transform = make_grid(size, size, ground)
    dsm = np.full_like(dem, canopy)
    return {
        "dem": dem,
        "dsm": dsm,
        "tf": transform,
        "parcel": box(20, 20, 200, 200),
        "pad": ground,
        "stands": [{
            "name": "driveway",
            "x": STAND[0],
            "y": STAND[1],
            "eye": ground + flight_check.EYE_M,
        }],
    }


def waypoint(x, y, height, photo=False):
    return {"x": x, "y": y, "h": height, "photo": photo}


def inspect(scene, path, **kwargs):
    return flight_check.inspect_path(
        path,
        scene["parcel"],
        scene["dem"],
        scene["tf"],
        scene["dsm"],
        scene["tf"],
        scene["pad"],
        scene["stands"],
        **kwargs,
    )


def write_kmz(path, xml):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("wpmz/waylines.wpml", xml)
    return path


def placemark(lon, lat, height, photo=False, poi=True, bad_tag=False):
    parts = [
        "<Placemark>",
        f"<Point><coordinates> {lon}, {lat}, 0 </coordinates></Point>",
        f"<wpml:executeHeight>{height}</wpml:executeHeight>",
    ]
    if photo:
        parts.append("<wpml:actionActuatorFunc>takePhoto</wpml:actionActuatorFunc>")
    if poi:
        parts.append(f"<wpml:waypointPoiPoint>{lon},{lat},0</wpml:waypointPoiPoint>")
    if bad_tag:
        parts.append("<wpml:waypointHeadingPoiPoint>0,0,0</wpml:waypointHeadingPoiPoint>")
    parts.append("</Placemark>")
    return "".join(parts)


def wpml(*marks):
    return "<?xml version=\"1.0\"?><kml><Document><Folder>" + "".join(marks) + "</Folder></Document></kml>"


def spike_scene(height, intrude, eye=100.0):
    """Aircraft at WAYPOINT, stand 60 m south, one crown on the midpoint."""
    scene = lot()
    ship = scene["pad"] + height
    scene["stands"] = [{"name": "north", "x": STAND[0], "y": STAND[1], "eye": eye}]
    los_height = eye + 0.5 * (ship - eye)
    paint(scene["dsm"], scene["tf"], SPIKE[0], SPIKE[1], los_height + intrude)
    block, along = flight_check.los_block(
        scene["dsm"], scene["tf"], STAND[0], STAND[1], eye, WAYPOINT[0], WAYPOINT[1], ship,
    )
    assert block == pytest.approx(intrude)
    assert along == pytest.approx(30.0)
    return scene


# --- sample, distance, crown window ---------------------------------------


def test_sample_reads_row_then_column_at_the_pixel_centre():
    grid, transform = make_grid(4, 4, 0.0)
    grid[0, 1] = 123.0
    grid[1, 0] = 456.0
    east_x, east_y = centre(transform, 0, 1)
    south_x, south_y = centre(transform, 1, 0)

    assert flight_check.sample(grid, transform, east_x, east_y) == 123.0
    assert flight_check.sample(grid, transform, south_x, south_y) == 456.0
    assert isinstance(flight_check.sample(grid, transform, east_x, east_y), float)


def test_sample_includes_the_north_and_west_edges_and_rejects_nodata():
    grid, transform = make_grid(4, 4, -10.0)
    grid[0, 0] = -32000.0
    grid[1, 1] = -32000.1
    grid[2, 2] = np.nan
    grid[3, 3] = np.inf

    # North and west edges belong to the first cell. South and east edges do not.
    assert flight_check.sample(grid, transform, 0.0, 4.0) == -32000.0
    assert flight_check.sample(grid, transform, 0.5, 3.5) == -32000.0
    assert flight_check.sample(grid, transform, 0.0, 0.0) is None
    assert flight_check.sample(grid, transform, 4.0, 3.5) is None
    assert flight_check.sample(grid, transform, -0.1, 3.5) is None
    assert flight_check.sample(grid, transform, 1.5, 2.5) is None
    assert flight_check.sample(grid, transform, 2.5, 1.5) is None
    assert flight_check.sample(grid, transform, 3.5, 0.5) is None


def test_sample_exact_boundary_moves_to_the_next_cell():
    grid, transform = make_grid(4, 4, 0.0)
    grid[1, 1] = 8.0
    # (1, 3) is the north edge of row 1 / west edge of col 1.
    assert flight_check.sample(grid, transform, 1.0, 3.0) == 8.0


def test_outside_m_is_zero_on_the_parcel_and_metres_beyond_it():
    parcel = box(0, 0, 10, 10)

    assert flight_check.outside_m(parcel, 5, 5) == 0.0
    assert flight_check.outside_m(parcel, 0, 5) == 0.0
    assert flight_check.outside_m(parcel, 10, 10) == 0.0
    assert flight_check.outside_m(parcel, 12, 5) == 2.0
    assert flight_check.outside_m(parcel, 12, 12) == pytest.approx(math.hypot(2, 2))


def test_window_peak_keeps_the_highest_cell_whose_centre_is_inside_the_radius():
    grid, transform = make_grid(12, 12, 1.0)
    row, col = 6, 6
    grid[row, col] = 3.0
    grid[row, col + 2] = 9.0
    x, y = centre(transform, row, col)

    peak, distance = flight_check.window_peak(grid, transform, x, y, 2.0)
    assert peak == 9.0
    assert distance == pytest.approx(2.0)

    peak, distance = flight_check.window_peak(grid, transform, x, y, 1.9)
    assert peak == 3.0
    assert distance == pytest.approx(0.0)


def test_window_peak_skips_nodata_ties_and_empty_windows():
    grid, transform = make_grid(12, 12, np.nan)
    grid[5, 5] = 7.0
    grid[6, 5] = 7.0
    grid[5, 6] = -32001.0
    x, y = centre(transform, 5, 5)

    peak, distance = flight_check.window_peak(grid, transform, x, y, 5.0)
    assert peak == 7.0
    assert isinstance(peak, float)
    assert distance == pytest.approx(0.0)

    grid[6, 5] = 8.0
    peak, distance = flight_check.window_peak(grid, transform, x, y, 5.0)
    assert peak == 8.0
    assert distance == pytest.approx(1.0)

    assert flight_check.window_peak(grid, transform, 10_000, 10_000, 15) == (None, None)
    empty, empty_tf = make_grid(4, 4, np.nan)
    empty_x, empty_y = centre(empty_tf, 1, 1)
    assert flight_check.window_peak(empty, empty_tf, empty_x, empty_y, 2) == (None, None)


# --- line of sight and stands ----------------------------------------------


def test_los_block_reports_the_worst_gap_and_ignores_the_ends():
    dsm, transform = make_grid(20, 120, 0.0)
    origin = (10.5, 10.5)
    target = (10.5, 90.5)  # 80 m north; samples every 5 m
    paint(dsm, transform, 10.5, 10.5, 999.0)  # under the stand, inside the first 3 m
    paint(dsm, transform, 10.5, 80.5, 999.0)  # 70 m along, inside the last 20 m
    paint(dsm, transform, 10.5, 50.5, 38.0)  # 40 m along, line of sight is 30 m

    worst, along = flight_check.los_block(
        dsm, transform, origin[0], origin[1], 10.0, target[0], target[1], 50.0,
    )
    assert worst == pytest.approx(8.0)
    assert along == pytest.approx(40.0)

    # A second, lower crown earlier on the same line does not replace it.
    paint(dsm, transform, 10.5, 30.5, 24.0)  # 20 m along, line of sight is 20 m
    worst, along = flight_check.los_block(
        dsm, transform, origin[0], origin[1], 10.0, target[0], target[1], 50.0,
    )
    assert worst == pytest.approx(8.0)
    assert along == pytest.approx(40.0)


def test_los_block_clear_and_short_lines_report_zero():
    dsm, transform = make_grid(20, 120, 0.0)
    clear, along = flight_check.los_block(dsm, transform, 10.5, 10.5, 20.0, 10.5, 90.5, 40.0)
    assert (clear, along) == (0.0, 0.0)

    paint(dsm, transform, 10.5, 15.5, 9_999.0)
    short, along = flight_check.los_block(dsm, transform, 10.5, 10.5, 0.0, 10.5, 20.5, 100.0)
    assert (short, along) == (0.0, 0.0)

    same, along = flight_check.los_block(dsm, transform, 10.5, 10.5, 0.0, 10.5, 10.9, 100.0)
    assert (same, along) == (0.0, 0.0)


def test_candidate_stands_keeps_the_driveway_and_open_ground_to_the_north():
    ground = 200.0
    dem, transform = make_grid(250, 250, ground)
    dsm = np.full_like(dem, ground + 2.0)
    home = (100.5, 100.5)
    parcel = box(0, 0, 250, 250)

    stands = flight_check.candidate_stands(parcel, dem, transform, dsm, transform, home)

    assert stands[0] == {
        "name": "driveway",
        "x": home[0],
        "y": home[1],
        "eye": ground + flight_check.EYE_M,
    }
    assert len(stands) == 41
    assert {item["name"] for item in stands[1:]} == {
        f"brg{bearing}d{dist}"
        for bearing in range(320, 361, 10)
        for dist in range(10, 81, 10)
    }


def test_candidate_stands_accepts_four_metres_of_canopy_and_rejects_more():
    ground = 200.0
    home = (100.5, 100.5)
    dem, transform = make_grid(250, 250, ground)
    dsm = np.full_like(dem, ground + 10.0)
    parcel = box(0, 0, 250, 250)
    rad = math.radians(360)
    open_x = home[0] + math.sin(rad) * 40
    open_y = home[1] + math.cos(rad) * 40

    paint(dsm, transform, open_x, open_y, ground + flight_check.STAND_TREE_M)
    stands = flight_check.candidate_stands(parcel, dem, transform, dsm, transform, home)
    assert [item["name"] for item in stands] == ["driveway", "brg360d40"]

    paint(dsm, transform, open_x, open_y, ground + flight_check.STAND_TREE_M + 0.01)
    stands = flight_check.candidate_stands(parcel, dem, transform, dsm, transform, home)
    assert [item["name"] for item in stands] == ["driveway"]


def test_candidate_stands_drops_trees_parcel_edges_and_missing_ground():
    ground = 200.0
    home = (100.5, 100.5)
    dem, transform = make_grid(250, 250, ground)
    dsm = np.full_like(dem, ground + 10.0)
    wide = box(0, 0, 250, 250)

    only_driveway = flight_check.candidate_stands(wide, dem, transform, dsm, transform, home)
    assert [item["name"] for item in only_driveway] == ["driveway"]

    # The driveway pin is kept even when it is outside the survey pins.
    elsewhere = box(0, 0, 10, 10)
    off_parcel = flight_check.candidate_stands(elsewhere, dem, transform, dsm, transform, home)
    assert [item["name"] for item in off_parcel] == ["driveway"]

    # Walk points more than 1 m outside a tight parcel are dropped.
    tight = box(100, 100, 101, 101)
    clipped = flight_check.candidate_stands(tight, dem, transform, dsm, transform, home)
    assert [item["name"] for item in clipped] == ["driveway"]

    paint(dem, transform, home[0], home[1], np.nan)
    assert flight_check.candidate_stands(wide, dem, transform, dsm, transform, home) == []

    small_dem, small_tf = make_grid(5, 5, ground, origin=(0, 0))
    small_dsm = np.full_like(small_dem, ground + 1.0)
    edge_home = (2.5, 2.5)
    off_raster = flight_check.candidate_stands(
        box(-50, -50, 50, 50), small_dem, small_tf, small_dsm, small_tf, edge_home,
    )
    assert [item["name"] for item in off_raster] == ["driveway"]


def test_best_block_keeps_the_least_obstructed_stand():
    dsm, transform = make_grid(20, 120, 0.0)
    paint(dsm, transform, 10.5, 50.5, 80.0)
    blocked = {"name": "blocked", "x": 10.5, "y": 10.5, "eye": 0.0}
    open_stand = {"name": "open", "x": 10.5, "y": 90.5, "eye": 0.0}

    block, where, _along = flight_check.best_block(
        dsm, transform, [blocked, open_stand], 10.5, 90.5, 50.0,
    )
    assert block == 0.0
    assert where == "open"

    block, where, _along = flight_check.best_block(
        dsm, transform, [open_stand, blocked], 10.5, 90.5, 50.0,
    )
    assert where == "open"

    block, where, along = flight_check.best_block(dsm, transform, [blocked], 10.5, 90.5, 50.0)
    assert where == "blocked"
    assert block > flight_check.LOS_BLOCK_MAX_M
    assert along > 0

    # Equal obstruction keeps the earlier stand.
    first = {"name": "first", "x": 10.5, "y": 10.5, "eye": 30.0}
    second = {"name": "second", "x": 10.5, "y": 10.5, "eye": 30.0}
    _block, where, _along = flight_check.best_block(
        dsm, transform, [first, second], 10.5, 90.5, 40.0,
    )
    assert where == "first"
    assert flight_check.best_block(dsm, transform, [], 10.5, 90.5, 40.0) == (0.0, None, 0.0)


def test_load_parcels_reprojects_and_unions_lon_lat_features(tmp_path):
    lon, lat = HOME
    delta = 0.0002
    gap = 0.002

    def feature(origin_lon):
        ring = [
            [origin_lon, lat],
            [origin_lon + delta, lat],
            [origin_lon + delta, lat + delta],
            [origin_lon, lat + delta],
            [origin_lon, lat],
        ]
        return {"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [ring]}}

    collection = {"type": "FeatureCollection", "features": [feature(lon), feature(lon + gap)]}
    path = tmp_path / "survey_area.geojson"
    path.write_text(json.dumps(collection), encoding="utf-8")

    parcel = flight_check.load_parcels(path)
    east, north = flight_check.TO_UTM.transform(lon + delta / 2, lat + delta / 2)
    east_2, north_2 = flight_check.TO_UTM.transform(lon + gap + delta / 2, lat + delta / 2)
    between_x, between_y = flight_check.TO_UTM.transform(lon + gap / 2, lat + delta / 2)

    assert east > 100_000
    assert north > 1_000_000
    assert flight_check.outside_m(parcel, east, north) == 0.0
    assert flight_check.outside_m(parcel, east_2, north_2) == 0.0
    assert flight_check.outside_m(parcel, between_x, between_y) > 1.0
    # The same numbers left in degrees are not on the parcel.
    assert flight_check.outside_m(parcel, lon, lat) > 1_000


def test_load_parcels_empty_and_broken_files(tmp_path):
    empty = tmp_path / "empty.geojson"
    empty.write_text('{"type":"FeatureCollection","features":[]}', encoding="utf-8")
    assert flight_check.load_parcels(empty).is_empty

    broken = tmp_path / "broken.geojson"
    broken.write_text("{", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        flight_check.load_parcels(broken)


# --- inspect_path -----------------------------------------------------------


def test_inspect_path_accepts_a_clear_photo():
    scene = lot()
    report = inspect(scene, [waypoint(*WAYPOINT, 50.0, photo=True)])

    assert report == {
        "failures": [],
        "warnings": [],
        "max_outside_m": 0.0,
        "min_crown_gap_m": 48.0,
        "min_near_gap_m": 48.0,
        "min_clear_m": 48.0,
        "max_h_m": 50.0,
        "max_agl_m": 50.0,
        "hidden_photos": 0,
        "points": 1,
        "photos": 1,
    }


def test_inspect_path_summarizes_the_lower_leg_and_only_photos_for_near_gap():
    scene = lot()
    path = [
        waypoint(80.5, 100.5, 40.0, photo=False),
        waypoint(120.5, 100.5, 70.0, photo=True),
    ]
    report = inspect(scene, path)

    assert report["failures"] == []
    assert report["warnings"] == []
    assert report["points"] == 2
    assert report["photos"] == 1
    assert report["min_crown_gap_m"] == 38.0
    assert report["min_near_gap_m"] == 68.0
    assert report["min_clear_m"] == 38.0
    assert report["max_h_m"] == 70.0
    assert report["max_agl_m"] == 70.0
    assert report["max_outside_m"] == 0.0


def test_inspect_path_empty_path_is_a_zero_report():
    report = inspect(lot(), [])

    assert report["failures"] == []
    assert report["warnings"] == []
    assert report["points"] == 0
    assert report["photos"] == 0
    assert report["max_outside_m"] == 0.0
    assert report["max_h_m"] == 0.0
    assert report["max_agl_m"] == 0.0
    assert report["min_crown_gap_m"] is None
    assert report["min_near_gap_m"] is None
    assert report["min_clear_m"] is None
    assert report["hidden_photos"] == 0


@pytest.mark.parametrize("extra, flagged", [(2.0, False), (2.5, True)])
def test_inspect_path_outside_allowance_is_two_metres(extra, flagged):
    scene = lot()
    report = inspect(scene, [waypoint(200.0 + extra, 100.5, 50.0)])

    assert report["max_outside_m"] == extra
    if flagged:
        assert report["failures"] == [
            f"waypoint 0 is {extra:.1f} m outside the property pins"
        ]
    else:
        assert report["failures"] == []


def test_inspect_path_can_record_an_excursion_without_failing():
    report = inspect(lot(), [waypoint(210.0, 100.5, 50.0)], fail_outside=False)

    assert report["failures"] == []
    assert report["max_outside_m"] == 10.0


@pytest.mark.parametrize("extra, flagged", [(0.05, False), (0.06, True)])
def test_inspect_path_driveway_cap(extra, flagged):
    height = flight_check.CAP_M + extra
    report = inspect(lot(), [waypoint(*WAYPOINT, height)])

    message = f"waypoint 0 is {height:.1f} m above the driveway"
    if flagged:
        assert report["failures"] == [message]
    else:
        assert message not in report["failures"]
        assert report["failures"] == []


@pytest.mark.parametrize("extra, flagged", [(0.0, False), (0.2, True)])
def test_inspect_path_ground_clearance_cap(extra, flagged):
    scene = lot()
    height = 50.0
    amsl = scene["pad"] + height
    agl = flight_check.AGL_MAX_M + extra
    paint(scene["dem"], scene["tf"], WAYPOINT[0], WAYPOINT[1], amsl - agl)
    report = inspect(scene, [waypoint(*WAYPOINT, height)])

    message = f"waypoint 0 is {agl:.1f} m above the ground"
    if flagged:
        assert report["failures"] == [message]
    else:
        assert report["failures"] == []


@pytest.mark.parametrize("shortfall, flagged", [(0.0, False), (0.5, True)])
def test_inspect_path_canopy_clearance(shortfall, flagged):
    scene = lot()
    height = 50.0
    amsl = scene["pad"] + height
    clear = (flight_check.CLEAR_M - 0.5) - shortfall
    scene["dsm"][:] = amsl - clear
    report = inspect(scene, [waypoint(*WAYPOINT, height, photo=False)])

    message = f"waypoint 0 is only {clear:.1f} m above the canopy under it"
    if flagged:
        assert report["failures"] == [message]
    else:
        assert report["failures"] == []


def test_inspect_path_missing_elevation_does_not_crash_off_the_raster():
    report = inspect(lot(), [waypoint(5_000.0, 5_000.0, 50.0)])

    # Nearest parcel corner is (200, 200), so the distance is 4800 * sqrt(2).
    assert report["failures"] == [
        "waypoint 0 is 6788.2 m outside the property pins",
        "waypoint 0 has no elevation",
    ]
    assert report["min_clear_m"] is None
    assert report["min_crown_gap_m"] is None


@pytest.mark.parametrize("gap, flagged", [(1.0, False), (0.5, True)])
def test_inspect_path_side_crown_must_stay_below_the_aircraft(gap, flagged):
    scene = lot()
    amsl = scene["pad"] + 50.0
    paint(scene["dsm"], scene["tf"], 105.5, 100.5, amsl - gap)
    report = inspect(scene, [waypoint(*WAYPOINT, 50.0, photo=False)])

    message = f"waypoint 0 has a crown 5 m to the side, {gap:.1f} m relative to the aircraft"
    if flagged:
        assert report["failures"] == [message]
    else:
        assert report["failures"] == []


@pytest.mark.parametrize(
    "gap, photo, flagged",
    [(10.0, True, False), (9.0, True, True), (9.0, False, False)],
)
def test_inspect_path_photo_near_crown(gap, photo, flagged):
    scene = lot()
    amsl = scene["pad"] + 50.0
    paint(scene["dsm"], scene["tf"], 105.5, 100.5, amsl - gap)
    report = inspect(scene, [waypoint(*WAYPOINT, 50.0, photo=photo)])

    message = f"photo 0 passes 5 m from a crown that is only {gap:.1f} m below"
    if flagged:
        assert report["failures"] == [message]
    else:
        assert report["failures"] == []
    if not photo:
        assert report["min_near_gap_m"] is None


@pytest.mark.parametrize("intrude, flagged", [(5.0, False), (6.0, True)])
def test_inspect_path_high_waypoint_line_of_sight(intrude, flagged):
    height = 116.0
    scene = spike_scene(height, intrude)
    report = inspect(scene, [waypoint(*WAYPOINT, height, photo=False)])

    message = (
        f"waypoint 0 is {height:.1f} m up and still hidden by {intrude:.1f} m of trees from north"
    )
    if flagged:
        assert report["failures"] == [message]
        assert report["hidden_photos"] == 0
    else:
        assert report["failures"] == []


def test_inspect_path_line_of_sight_depends_on_photo_height_and_mode():
    blocked_high = spike_scene(116.0, 6.0)
    high_photo = [waypoint(*WAYPOINT, 116.0, photo=True)]
    high_climb = [waypoint(*WAYPOINT, 116.0, photo=False)]

    photo_only = inspect(blocked_high, high_photo, los="photo")
    assert any("still hidden" in line for line in photo_only["failures"])
    climb = inspect(blocked_high, high_climb, los="photo")
    assert climb["failures"] == []
    assert climb["hidden_photos"] == 0

    # los="off" does not fail a high waypoint. A blocked photo is still warned.
    warned = inspect(blocked_high, high_photo, los="off")
    assert warned["failures"] == []
    assert warned["warnings"] == [
        "1 photos are behind trees from the driveway and from the open ground to the north"
    ]
    silent = inspect(blocked_high, high_climb, los="off")
    assert silent["failures"] == []
    assert silent["warnings"] == []

    blocked_low = spike_scene(50.0, 6.0)
    low_photo = inspect(blocked_low, [waypoint(*WAYPOINT, 50.0, photo=True)])
    assert low_photo["failures"] == []
    assert low_photo["hidden_photos"] == 1
    assert low_photo["warnings"] == [
        "1 photos are behind trees from the driveway and from the open ground to the north"
    ]
    low_climb = inspect(blocked_low, [waypoint(*WAYPOINT, 50.0, photo=False)])
    assert low_climb["failures"] == []
    assert low_climb["warnings"] == []

    both = inspect(
        blocked_low,
        [waypoint(*WAYPOINT, 50.0, photo=True), waypoint(*WAYPOINT, 50.0, photo=True)],
    )
    assert both["hidden_photos"] == 2
    assert both["warnings"] == [
        "2 photos are behind trees from the driveway and from the open ground to the north"
    ]


def test_inspect_path_clearance_uses_the_height_interpolated_between_waypoints():
    scene = lot()
    paint(scene["dsm"], scene["tf"], 100.5, 100.5, 140.0)
    report = inspect(scene, [
        waypoint(70.5, 100.5, 40.0),
        waypoint(130.5, 100.5, 80.0),
    ])

    assert report["failures"] == [
        "between 0 and 1 is only 20.0 m above the canopy under it"
    ]
    assert report["min_clear_m"] == 20.0


def test_inspect_path_samples_ground_between_waypoints():
    scene = lot()
    paint(scene["dem"], scene["tf"], 100.5, 100.5, 40.0)
    report = inspect(scene, [
        waypoint(70.5, 100.5, 50.0),
        waypoint(130.5, 100.5, 50.0),
    ])

    assert report["failures"] == []
    assert report["max_agl_m"] == 110.0


def test_inspect_path_flags_a_segment_that_cuts_the_boundary_once():
    scene = lot()
    scene["parcel"] = unary_union([box(40, 80, 70, 130), box(130, 80, 160, 130)])
    report = inspect(scene, [
        waypoint(55.5, 100.5, 50.0),
        waypoint(145.5, 100.5, 50.0),
    ])

    assert report["failures"] == [
        "between 0 and 1 is 5.5 m outside the property pins"
    ]
    assert report["max_outside_m"] == 29.5


def test_inspect_path_stops_collecting_sample_failures_after_forty():
    scene = lot()
    scene["dem"][:] = np.nan
    scene["dsm"][:] = np.nan
    path = [waypoint(*WAYPOINT, 50.0) for _ in range(50)]
    report = inspect(scene, path)

    assert len(report["failures"]) == 41
    assert all("has no elevation" in line for line in report["failures"])
    assert report["points"] == 50


# --- KMZ parsing and the command -------------------------------------------


def test_parse_kmz_reads_height_photo_and_utm(tmp_path):
    lon, lat = HOME
    xml = wpml(
        placemark(lon, lat, 42.5, photo=True),
        placemark(lon - 0.001, lat + 0.001, 10, photo=False),
    )
    points, text = flight_check.parse_kmz(write_kmz(tmp_path / "mission.kmz", xml))
    east, north = flight_check.TO_UTM.transform(lon, lat)

    assert "waypointPoiPoint" in text
    assert len(points) == 2
    assert points[0]["lon"] == lon
    assert points[0]["lat"] == lat
    assert points[0]["h"] == 42.5
    assert points[0]["photo"] is True
    assert points[0]["x"] == pytest.approx(east)
    assert points[0]["y"] == pytest.approx(north)
    assert points[1]["photo"] is False
    assert points[1]["h"] == 10.0
    assert points[1]["x"] != pytest.approx(east)


def test_parse_kmz_missing_members_raise(tmp_path):
    empty = tmp_path / "empty.kmz"
    with zipfile.ZipFile(empty, "w") as archive:
        archive.writestr("doc.kml", "<kml/>")
    with pytest.raises(KeyError):
        flight_check.parse_kmz(empty)

    broken = wpml("<Placemark><wpml:executeHeight>10</wpml:executeHeight></Placemark>")
    with pytest.raises(IndexError):
        flight_check.parse_kmz(write_kmz(tmp_path / "broken.kmz", broken))


def test_check_kmz_rejects_bad_tags_before_reading_rasters(tmp_path, monkeypatch):
    def refuse(path):
        raise AssertionError(f"should not read {path}")

    monkeypatch.setattr(flight_check, "load_raster", refuse)
    monkeypatch.setattr(flight_check, "load_parcels", refuse)
    kmz = write_kmz(
        tmp_path / "bad.kmz",
        wpml(placemark(*HOME, 40, photo=True, poi=False, bad_tag=True)),
    )

    with pytest.raises(SystemExit, match="waypointHeadingPoiPoint"):
        flight_check.check_kmz(kmz, "survey.geojson", "dem.tif", "dsm.tif", 500.0, HOME)

    missing = write_kmz(tmp_path / "missing.kmz", wpml(placemark(*HOME, 40, poi=False)))
    with pytest.raises(SystemExit, match="waypointPoiPoint"):
        flight_check.check_kmz(missing, "survey.geojson", "dem.tif", "dsm.tif", 500.0, HOME)


def test_check_kmz_assembles_a_report_for_a_clean_mission(tmp_path, monkeypatch):
    lon, lat = HOME
    east, north = flight_check.TO_UTM.transform(lon, lat)
    dem, transform = make_grid(300, 300, 400.0, origin=(east - 150, north - 150))
    dsm = np.full_like(dem, 403.0)
    parcel = box(east - 120, north - 120, east + 120, north + 120)

    def fake_raster(path):
        return (dem, transform) if Path(path).name.startswith("dem") else (dsm, transform)

    monkeypatch.setattr(flight_check, "load_raster", fake_raster)
    monkeypatch.setattr(flight_check, "load_parcels", lambda path: parcel)
    kmz = write_kmz(tmp_path / "clean.kmz", wpml(placemark(lon, lat, 50, photo=True)))

    report = flight_check.check_kmz(kmz, "survey_area.geojson", "dem_clip.tif", "dsm_clip.tif", 400.0, HOME)

    assert report["bad_tag"] is False
    assert report["failures"] == []
    assert report["warnings"] == []
    assert report["points"] == 1
    assert report["photos"] == 1
    assert report["stands"] == 41
    assert report["max_outside_m"] == 0.0
    assert report["min_clear_m"] == 47.0


def test_main_usage_and_printed_report(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["flight_check.py"])
    with pytest.raises(SystemExit) as usage:
        flight_check.main()
    assert usage.value.code == 2
    assert "Usage: python flight_check.py check mission.kmz" in capsys.readouterr().out

    monkeypatch.setattr(sys, "argv", ["flight_check.py", "check"])
    with pytest.raises(SystemExit) as missing:
        flight_check.main()
    assert missing.value.code == 2
    capsys.readouterr()

    seen = {}

    def fake_check(kmz, survey, dem_path, dsm_path, pad, home):
        seen["args"] = (kmz, survey, dem_path, dsm_path, pad, home)
        return {
            "failures": [],
            "warnings": ["one photo is close to the trees"],
            "max_outside_m": 0.0,
            "min_crown_gap_m": 12.0,
            "min_near_gap_m": 11.0,
            "min_clear_m": 31.0,
            "max_h_m": 80.0,
            "max_agl_m": 80.0,
            "hidden_photos": 0,
            "points": 4,
            "photos": 3,
            "stands": 6,
        }

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "flight_check.py",
            "check",
            "mission.kmz",
            "--survey",
            "survey_area.geojson",
            "--dem",
            "dem_clip.tif",
            "--dsm",
            "dsm_clip.tif",
            "--pad-z",
            "500",
            "--home-lon",
            str(HOME[0]),
            "--home-lat",
            str(HOME[1]),
        ],
    )
    monkeypatch.setattr(flight_check, "check_kmz", fake_check)
    flight_check.main()
    passed = capsys.readouterr().out
    assert "points 4 photos 3" in passed
    assert "stands 6" in passed
    assert "warn one photo is close to the trees" in passed
    assert passed.strip().endswith("pass")
    kmz, survey, dem_path, dsm_path, pad, home = seen["args"]
    assert kmz == Path("mission.kmz")
    assert survey.name == "survey_area.geojson"
    assert dem_path.name == "dem_clip.tif"
    assert dsm_path.name == "dsm_clip.tif"
    assert pad == 500.0
    assert home == HOME

    def failing_check(*_args):
        report = fake_check(*_args)
        report["failures"] = [f"boom {index}" for index in range(30)]
        report["warnings"] = []
        return report

    monkeypatch.setattr(flight_check, "check_kmz", failing_check)
    with pytest.raises(SystemExit) as failed:
        flight_check.main()
    assert failed.value.code == 1
    lines = capsys.readouterr().out.splitlines()
    fail_lines = [line for line in lines if line.startswith("FAIL ")]
    assert fail_lines[0] == "FAIL boom 0"
    assert fail_lines[-1] == "FAIL boom 24"
    assert len(fail_lines) == 25
    assert "30 failures" in lines
