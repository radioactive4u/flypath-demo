"""Filed towers inside a survey, and a soft keep-off for the flight path.

The list is the ISED spectrum-licence site map. Sectors on one mast collapse
to one pin. A structure under 15 m is left out so a rooftop small cell does
not flood the note. A broadcast mast that is not on this map is not shown.

The aircraft stays more than 8 m off a pin when another path inside the drawn
area still works. If the way around is illegal, the path may still cross, and
the note says so. A filed mast taller than the canopy file is the height used
on that crossing, and beside the pin it counts in the existing crown check.

prepare() looks the sites up. If the map does not answer, the plan still
writes and the note says the list is missing.
"""
import json
import math
import urllib.parse
import urllib.request

import flight_check
from shapely.geometry import Point

QUERY = (
    "https://services.arcgis.com/wjcPoefzjpzCgffS/arcgis/rest/services/"
    "Spectrum_Licences_Site_Data/FeatureServer/0/query"
)
FIELDS = "LICENSEE,LOCATION,LATITUDE,LONGITUDE,STUCT_HT,TX_ANT_HT,SITE_ELEV,SERVICE"
PAGE = 200
BUFFER_M = 30.0
MIN_STRUCTURE_M = 15.0
OVER_M = 8.0
SHIFT_M = (10.0, 16.0, 24.0)

LOOKED = False
WARNING = None
TRUNCATED = False
SITES = []
PARCEL = None


def num(value):
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def metres(value):
    if abs(value - round(value)) < 0.05:
        return str(int(round(value)))
    return "%.1f" % value


def envelope(parcel):
    minx, miny, maxx, maxy = parcel.buffer(BUFFER_M).bounds
    lons = []
    lats = []
    for x, y in ((minx, miny), (minx, maxy), (maxx, miny), (maxx, maxy)):
        lon, lat = flight_check.TO_LL.transform(x, y)
        lons.append(lon)
        lats.append(lat)
    return min(lons), min(lats), max(lons), max(lats)


def fetch_rows(box):
    """Pages of spectrum sites whose pins fall in a west,south,east,north box."""
    west, south, east, north = box
    rows = []
    offset = 0
    truncated = False
    while True:
        params = {
            "geometry": "%.6f,%.6f,%.6f,%.6f" % (west, south, east, north),
            "geometryType": "esriGeometryEnvelope",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": FIELDS,
            "returnGeometry": "false",
            "resultRecordCount": str(PAGE),
            "resultOffset": str(offset),
            "f": "json",
        }
        url = QUERY + "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(url, headers={"User-Agent": "FlyPath"})
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if isinstance(payload, dict) and payload.get("error"):
            message = (payload["error"].get("message") or "query failed")[:160]
            raise ValueError(message)
        feats = payload.get("features") or []
        rows.extend(feats)
        offset += len(feats)
        if not feats or (not payload.get("exceededTransferLimit") and len(feats) < PAGE):
            break
        if offset > 5000:
            truncated = True
            break
    return rows, truncated


def dedupe(rows, parcel, dem, dem_tf, dsm, dsm_tf):
    groups = {}
    for row in rows:
        attrs = row.get("attributes") or {}
        lat = num(attrs.get("LATITUDE"))
        lon = num(attrs.get("LONGITUDE"))
        if lat is None or lon is None:
            continue
        key = (round(lat, 4), round(lon, 4))
        structure = num(attrs.get("STUCT_HT"))
        antenna = num(attrs.get("TX_ANT_HT"))
        elev = num(attrs.get("SITE_ELEV"))
        group = groups.get(key)
        if group is None:
            groups[key] = {
                "lat": lat,
                "lon": lon,
                "structure_m": structure,
                "antenna_m": antenna,
                "site_elev": elev,
                "licensee": (attrs.get("LICENSEE") or "").strip(),
                "location": (attrs.get("LOCATION") or "").strip(),
            }
            continue
        if structure is not None and (group["structure_m"] is None or structure > group["structure_m"]):
            group["structure_m"] = structure
            group["lat"] = lat
            group["lon"] = lon
            if attrs.get("LICENSEE"):
                group["licensee"] = str(attrs["LICENSEE"]).strip()
            if attrs.get("LOCATION"):
                group["location"] = str(attrs["LOCATION"]).strip()
            if elev is not None:
                group["site_elev"] = elev
        if antenna is not None and (group["antenna_m"] is None or antenna > group["antenna_m"]):
            group["antenna_m"] = antenna
    sites = []
    for group in groups.values():
        if group["structure_m"] is None or group["structure_m"] < MIN_STRUCTURE_M:
            continue
        x, y = flight_check.TO_UTM.transform(group["lon"], group["lat"])
        point = Point(x, y)
        edge = 0.0 if parcel.covers(point) else float(parcel.distance(point))
        if edge > BUFFER_M + 0.5:
            continue
        group["x"] = x
        group["y"] = y
        group["edge_m"] = edge
        group["dem"] = flight_check.sample(dem, dem_tf, x, y) if dem is not None else None
        group["dsm"] = flight_check.sample(dsm, dsm_tf, x, y) if dsm is not None else None
        sites.append(group)
    sites.sort(key=lambda site: -site["lat"])
    return sites


def prepare(parcel, dem, dem_tf, dsm, dsm_tf):
    """Load towers for this survey. A failed lookup does not stop the plan."""
    global LOOKED, WARNING, TRUNCATED, SITES, PARCEL
    LOOKED = True
    WARNING = None
    TRUNCATED = False
    SITES = []
    PARCEL = parcel
    try:
        rows, TRUNCATED = fetch_rows(envelope(parcel))
        SITES = dedupe(rows, parcel, dem, dem_tf, dsm, dsm_tf)
    except (OSError, ValueError, TimeoutError, json.JSONDecodeError) as exc:
        WARNING = (
            "The spectrum-site map did not answer, so this plan does not know "
            "the masts here. Look them up before you fly."
        )
        print("towers unavailable", type(exc).__name__, str(exc)[:120], flush=True)
        return
    print("towers", len(SITES), flush=True)
    for site in SITES:
        print(" ", one_line(site), flush=True)


def one_line(site):
    antenna = ""
    if site.get("antenna_m"):
        antenna = ", antennas %s m" % metres(site["antenna_m"])
    return "%s %s  %.5f, %.5f  structure %s m%s" % (
        site.get("licensee") or "site",
        site.get("location") or "",
        site["lat"], site["lon"],
        metres(site["structure_m"]),
        antenna,
    )


def short_name(site):
    return site.get("licensee") or site.get("location") or "tower"


def over(x, y):
    best = None
    best_d = None
    for site in SITES:
        dist = math.hypot(x - site["x"], y - site["y"])
        if dist < OVER_M and (best_d is None or dist < best_d):
            best = site
            best_d = dist
    return best


def shift_candidates(site, x, y):
    """Nearby spots, closest first, starting on the side the photo already sits."""
    dx = x - site["x"]
    dy = y - site["y"]
    base = math.atan2(dx, dy) if math.hypot(dx, dy) >= 0.5 else 0.0
    for dist in SHIFT_M:
        for deg in (0, 45, -45, 90, -90, 135, -135, 180):
            rad = base + math.radians(deg)
            yield site["x"] + math.sin(rad) * dist, site["y"] + math.cos(rad) * dist


def top_amsl(site):
    ground = site["dem"] if site.get("dem") is not None else site.get("site_elev")
    if ground is None or site.get("structure_m") is None:
        return None
    return ground + site["structure_m"]


def _top_within(x, y, radius):
    best = None
    for site in SITES:
        if math.hypot(x - site["x"], y - site["y"]) <= radius:
            top = top_amsl(site)
            if top is not None and (best is None or top > best):
                best = top
    return best


def raise_windows(x, y, peak, near):
    """Treat a filed mast inside the crown windows as canopy."""
    crown = _top_within(x, y, flight_check.CROWN_RADIUS_M)
    close = _top_within(x, y, flight_check.NEAR_RADIUS_M)
    if crown is not None and (peak is None or crown > peak):
        peak = crown
    if close is not None and (near is None or close > near):
        near = close
    return peak, near


def mast_canopy(x, y, canopy):
    """The filed tip, when this sample is on the mast and the canopy file is shorter."""
    site = over(x, y)
    if site is None:
        return canopy
    top = top_amsl(site)
    if top is None:
        return canopy
    if canopy is None or top > canopy:
        return top
    return canopy


def segment_hit(ax, ay, bx, by, tx, ty):
    dx = bx - ax
    dy = by - ay
    len2 = dx * dx + dy * dy
    if len2 < 1e-6:
        return math.hypot(tx - ax, ty - ay), 0.0
    raw = ((tx - ax) * dx + (ty - ay) * dy) / len2
    clamped = max(0.0, min(1.0, raw))
    px = ax + clamped * dx
    py = ay + clamped * dy
    return math.hypot(tx - px, ty - py), clamped


def _clear_of_masts(ax, ay, bx, by):
    for site in SITES:
        dist, _t = segment_hit(ax, ay, bx, by, site["x"], site["y"])
        if dist < OVER_M - 0.05:
            return False
    return True


def _shoulder(left, right):
    ax, ay = left
    bx, by = right
    dx = bx - ax
    dy = by - ay
    length = math.hypot(dx, dy)
    if length < 1:
        return None
    best = None
    for site in SITES:
        dist, t = segment_hit(ax, ay, bx, by, site["x"], site["y"])
        if dist < OVER_M and 0.02 < t < 0.98 and (best is None or dist < best[0]):
            best = (dist, site)
    if best is None or PARCEL is None:
        return None
    site = best[1]
    nx = -dy / length
    ny = dx / length
    clear = OVER_M + 2.0
    choices = []
    for sign in (1.0, -1.0):
        sx = site["x"] + nx * clear * sign
        sy = site["y"] + ny * clear * sign
        if flight_check.outside_m(PARCEL, sx, sy) > 1.0:
            continue
        if not _clear_of_masts(ax, ay, sx, sy) or not _clear_of_masts(sx, sy, bx, by):
            continue
        added = math.hypot(sx - ax, sy - ay) + math.hypot(bx - sx, by - sy)
        choices.append((added, sx, sy))
    if not choices:
        return None
    choices.sort()
    return choices[0][1], choices[0][2]


def bend_route(route):
    """Insert a shoulder where a straight run would fly over a mast.

    Returns the original route and no shoulders when no legal shoulder exists.
    The caller then keeps the straight run.
    """
    if not SITES or PARCEL is None or len(route) < 2:
        return route, ()
    points = list(route)
    shoulders = []
    changed = False
    for _guard in range(8):
        nxt = [points[0]]
        grew = False
        for left, right in zip(points, points[1:]):
            shoulder = _shoulder(left, right)
            if shoulder is not None:
                nxt.append(shoulder)
                shoulders.append(shoulder)
                grew = True
            nxt.append(right)
        points = nxt
        if not grew:
            break
        changed = True
    if not changed:
        return route, ()
    keys = tuple((round(x, 1), round(y, 1)) for x, y in shoulders)
    return points, keys


def _canopy_sentence(site):
    dem = site.get("dem")
    dsm = site.get("dsm")
    if dem is None or dsm is None:
        if site.get("site_elev") is not None:
            return (
                "The canopy file has no height at this pin. The filing ground is %s m."
                % metres(site["site_elev"])
            )
        return "The canopy file has no height at this pin."
    hag = dsm - dem
    if site["structure_m"] - hag > 2:
        return (
            "The canopy file shows about %s m here. The filing is %s m, so a crossing treats the mast as %s m."
            % (metres(hag), metres(site["structure_m"]), metres(site["structure_m"]))
        )
    return "The canopy file shows about %s m here." % metres(hag)


def _bullet(site, pads):
    antenna = ""
    if site.get("antenna_m"):
        antenna = ", antennas centred at %s m" % metres(site["antenna_m"])
    if site["edge_m"] <= 1:
        where = "Inside the drawn area."
    else:
        where = "Within %s m of the edge." % metres(site["edge_m"])
    on_pad = []
    for pad in pads or []:
        if math.hypot(pad["x"] - site["x"], pad["y"] - site["y"]) < OVER_M:
            on_pad.append(pad["name"])
    pad_line = ""
    if on_pad:
        pad_line = " %s is within 8 m of this mast. Takeoff stays on the marked pad." % " and ".join(on_pad)
    return "- %s, %s, %.5f, %.5f. Structure %s m%s. %s %s%s" % (
        site.get("licensee") or "Unknown licensee",
        site.get("location") or "filed site",
        site["lat"], site["lon"],
        metres(site["structure_m"]),
        antenna,
        where,
        _canopy_sentence(site),
        pad_line,
    )


def _crossed_sites(written):
    found = []
    seen = set()
    for item in written or []:
        path = item.get("path") or []
        for left, right in zip(path, path[1:]):
            if "x" not in left or "x" not in right:
                continue
            for site in SITES:
                dist, _t = segment_hit(left["x"], left["y"], right["x"], right["y"], site["x"], site["y"])
                key = (round(site["lat"], 5), round(site["lon"], 5))
                if dist < OVER_M and key not in seen:
                    seen.add(key)
                    found.append(site)
    return found


def report(written, reasons, pads):
    """The tower note for the flight README. Empty when lookup never ran."""
    if not LOOKED:
        return ""
    if WARNING:
        return "Towers in this area\n\n" + WARNING
    intro = (
        "Towers in this area\n\n"
        "ISED spectrum sites with a structure of 15 m or taller, inside the drawn "
        "area or within 30 m of its edge. One line per mast. A broadcast tower that "
        "is not on this list is not shown. The route stays more than 8 m off a mast "
        "when another path inside the area still works. A photo on a mast moves a "
        "short distance if that spot is still legal. Beside the mast, the filed height "
        "counts in the canopy check. On a crossing that cannot move, a filed mast "
        "taller than the canopy file is the height used."
    )
    if TRUNCATED:
        intro += " The list stopped after 5000 records."
    if not SITES:
        return (
            "Towers in this area\n\n"
            "No spectrum site with a structure of 15 m or taller is filed inside the "
            "drawn area or within 30 m of its edge. A broadcast tower that is not on "
            "the ISED spectrum map is not shown."
        )
    lines = [intro, ""]
    lines.extend(_bullet(site, pads) for site in SITES)
    shifted = 0
    bends = 0
    for item in written or []:
        for point in item.get("path") or []:
            if point.get("photo") and point.get("off_tower"):
                shifted += 1
            if point.get("src") == "tower":
                bends += 1
    crossed = _crossed_sites(written)
    extra = []
    if shifted:
        extra.append("%d photo%s moved off a mast." % (shifted, "" if shifted == 1 else "s"))
    tower_left = (reasons or {}).get("tower") or 0
    if tower_left:
        extra.append(
            "%d grid point%s sat on a mast and %s left out."
            % (tower_left, "" if tower_left == 1 else "s", "was" if tower_left == 1 else "were")
        )
    if bends:
        extra.append("The path bends around a mast so it does not fly over the pin.")
    if crossed:
        names = ", ".join(
            "%s at %.5f, %.5f" % (short_name(site), site["lat"], site["lon"]) for site in crossed
        )
        extra.append(
            "The path still crosses %s. No other legal path stayed inside the area." % names
        )
    if extra:
        lines.append("")
        lines.extend(extra)
    return "\n".join(lines) + "\n"
