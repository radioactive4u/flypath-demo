"""Field book for municipal DJI RC 2 jobs.

The controller shows the pencil name. Replacing the KMZ does not change that
name, and a lot of flights share a waypoint count, so the count is not a name.
Work cards stay penciled 1, 2, 3, and 4. This book says what each number holds
at the pad you are parked at.

Four cards matches four batteries. One load never mixes two pads, because the
heights are relative to the spot the aircraft lifts off.
"""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
import kmz_shell

JOBS = ROOT / "jobs"
CARDS_PATH = ROOT / "cards.json"
BOOK_TEMPLATE = ROOT / "book.html"
PS1 = ROOT / "rc_mtp.ps1"

# Slots listed here are left untouched unless the book sets replace_home.
# This demo ships none. A local cards file can still name slots to keep.
PROTECTED = {}

# Shown on a card that this stop is not using. 8 points is clear of the
# 2/4/5/6 setup missions and of every survey file (the shortest is 20).
PARKED_POINTS = 8
PARKED_HEIGHT_M = 40.0
WORK_CARDS = 4

NOTES = {}


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def meters(lat1, lon1, lat2, lon2):
    lat = math.radians((lat1 + lat2) / 2.0)
    dy = (lat2 - lat1) * 111320.0
    dx = (lon2 - lon1) * 111320.0 * math.cos(lat)
    return math.hypot(dx, dy)


def mission_seconds(path):
    """Same clock as plan_kaslo.mission_seconds. path items are lat, lon, photo."""
    seconds = 3.0
    last_photo = None
    if path and path[0]["photo"]:
        last_photo = seconds
    for left, right in zip(path, path[1:]):
        seconds += meters(left["lat"], left["lon"], right["lat"], right["lon"]) / 5.0
        if not right["photo"]:
            continue
        if last_photo is not None and seconds - last_photo < 5.0:
            seconds += 5.0 - (seconds - last_photo)
        last_photo = seconds
    return seconds


def downsample(points, limit=48):
    if len(points) <= limit:
        chosen = points
    else:
        step = (len(points) - 1) / (limit - 1)
        chosen = [points[round(i * step)] for i in range(limit)]
        chosen[0] = points[0]
        chosen[-1] = points[-1]
    return [[round(point["lat"], 6), round(point["lon"], 6)] for point in chosen]


def parse_kmz(path):
    path = Path(path)
    with zipfile.ZipFile(path) as archive:
        text = archive.read("wpmz/template.kml").decode("utf-8")
    author = re.search(r"<wpml:author>([^<]*)</wpml:author>", text)
    chunks = [part.split("</Placemark>")[0] for part in text.split("<Placemark>")[1:]]
    if not chunks:
        raise RuntimeError(path.name + " has no waypoints")
    coord_re = re.compile(
        r"<coordinates>\s*([-\d.]+)\s*,\s*([-\d.]+)"
    )
    height_re = re.compile(r"<wpml:executeHeight>([-+\d.]+)</wpml:executeHeight>")
    path_points = []
    for chunk in chunks:
        found = coord_re.search(chunk)
        if not found:
            raise RuntimeError(path.name + " has a waypoint with no coordinate")
        lon = float(found.group(1))
        lat = float(found.group(2))
        height = height_re.search(chunk)
        path_points.append({
            "lat": lat,
            "lon": lon,
            "h": float(height.group(1)) if height else 0.0,
            "photo": "takePhoto" in chunk,
        })
    dist = 0.0
    for left, right in zip(path_points, path_points[1:]):
        dist += meters(left["lat"], left["lon"], right["lat"], right["lon"])
    seconds = mission_seconds(path_points)
    name = author.group(1).strip() if author else path.stem
    return {
        "name": name,
        "file": str(path.resolve()),
        "sha256": sha256_file(path),
        "points": len(path_points),
        "photos": sum(1 for point in path_points if point["photo"]),
        "minutes": round(seconds / 60.0, 1),
        "seconds": round(seconds, 1),
        "km": round(dist / 1000.0, 2),
        "max_m": round(max(point["h"] for point in path_points), 1),
        "lat": path_points[0]["lat"],
        "lon": path_points[0]["lon"],
        "sketch": downsample(path_points),
    }


def load_zones(path):
    if not path:
        return []
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    zones = []
    for feature in data.get("features", []):
        lon, lat = feature["geometry"]["coordinates"][:2]
        props = feature.get("properties") or {}
        zones.append({
            "name": props.get("name") or "Pad",
            "number": props.get("flight"),
            "lat": lat,
            "lon": lon,
            "ground_m": None if props.get("elevation_m") is None else round(float(props["elevation_m"]), 1),
        })
    return zones


def nearest_zone(flight, zones):
    best = None
    best_m = None
    for zone in zones:
        gap = meters(flight["lat"], flight["lon"], zone["lat"], zone["lon"])
        if gap <= 40 and (best_m is None or gap < best_m):
            best = zone
            best_m = gap
    return best


def pad_number(name):
    match = re.search(r"(\d+)", name or "")
    return int(match.group(1)) if match else None


def letter_key(name):
    match = re.search(r"(\d+)\s*([A-Z])?\s*$", (name or "").strip())
    if not match:
        return (999, name or "")
    return (int(match.group(1)), match.group(2) or "")


def placemark(idx, point, group_id, gimbal):
    actions = ""
    if gimbal:
        actions = f"""        <wpml:actionGroup>
          <wpml:actionGroupId>{group_id}</wpml:actionGroupId>
          <wpml:actionGroupStartIndex>{idx}</wpml:actionGroupStartIndex>
          <wpml:actionGroupEndIndex>{idx}</wpml:actionGroupEndIndex>
          <wpml:actionGroupMode>sequence</wpml:actionGroupMode>
          <wpml:actionTrigger>
            <wpml:actionTriggerType>reachPoint</wpml:actionTriggerType>
          </wpml:actionTrigger>
          <wpml:action>
            <wpml:actionId>0</wpml:actionId>
            <wpml:actionActuatorFunc>gimbalRotate</wpml:actionActuatorFunc>
            <wpml:actionActuatorFuncParam>
              <wpml:gimbalHeadingYawBase>aircraft</wpml:gimbalHeadingYawBase>
              <wpml:gimbalRotateMode>absoluteAngle</wpml:gimbalRotateMode>
              <wpml:gimbalPitchRotateEnable>1</wpml:gimbalPitchRotateEnable>
              <wpml:gimbalPitchRotateAngle>-90</wpml:gimbalPitchRotateAngle>
              <wpml:gimbalRollRotateEnable>0</wpml:gimbalRollRotateEnable><wpml:gimbalRollRotateAngle>0</wpml:gimbalRollRotateAngle>
              <wpml:gimbalYawRotateEnable>0</wpml:gimbalYawRotateEnable><wpml:gimbalYawRotateAngle>0</wpml:gimbalYawRotateAngle>
              <wpml:gimbalRotateTimeEnable>1</wpml:gimbalRotateTimeEnable><wpml:gimbalRotateTime>3.0</wpml:gimbalRotateTime>
              <wpml:payloadPositionIndex>0</wpml:payloadPositionIndex>
            </wpml:actionActuatorFuncParam>
          </wpml:action>
        </wpml:actionGroup>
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
          <wpml:waypointHeadingMode>followWayline</wpml:waypointHeadingMode>
          <wpml:waypointHeadingAngle>0</wpml:waypointHeadingAngle>
          <wpml:waypointPoiPoint>0.000000,0.000000,0.000000</wpml:waypointPoiPoint>
          <wpml:waypointHeadingAngleEnable>0</wpml:waypointHeadingAngleEnable>
          <wpml:waypointHeadingPathMode>followBadArc</wpml:waypointHeadingPathMode>
          <wpml:waypointHeadingPoiIndex>0</wpml:waypointHeadingPoiIndex>
        </wpml:waypointHeadingParam>
        <wpml:waypointTurnParam>
          <wpml:waypointTurnMode>toPointAndStopWithDiscontinuityCurvature</wpml:waypointTurnMode>
          <wpml:waypointTurnDampingDist>0</wpml:waypointTurnDampingDist>
        </wpml:waypointTurnParam>
        <wpml:useStraightLine>1</wpml:useStraightLine>
{actions}        <wpml:waypointGimbalHeadingParam>
          <wpml:waypointGimbalPitchAngle>-90</wpml:waypointGimbalPitchAngle>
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


def parked_ring(lat, lon):
    points = []
    for index in range(PARKED_POINTS):
        angle = math.radians(index * (360.0 / PARKED_POINTS))
        north = 12.0 * math.cos(angle)
        east = 12.0 * math.sin(angle)
        points.append({
            "lat": lat + north / 111320.0,
            "lon": lon + east / (111320.0 * math.cos(math.radians(lat))),
            "h": PARKED_HEIGHT_M,
            "photo": False,
        })
    return points


def shell_members(shell):
    if shell:
        with zipfile.ZipFile(shell) as src:
            return [(item, src.read(item)) for item in src.namelist()]
    return [
        ("wpmz/template.kml", kmz_shell.TEMPLATE_KML.encode("utf-8")),
        ("wpmz/waylines.wpml", kmz_shell.WAYLINES_WPML.encode("utf-8")),
    ]


def write_parked(dest, lat, lon, shell):
    marks = []
    for index, point in enumerate(parked_ring(lat, lon)):
        marks.append(placemark(index, point, 1 if index == 0 else 0, index == 0))
    body = "\n".join(marks)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as dst:
        for item, raw in shell_members(shell):
            if item.endswith("template.kml") or item.endswith("waylines.wpml"):
                text = raw.decode("utf-8")
                found = re.search(r"<wpml:author>[^<]*</wpml:author>", text)
                if item.endswith("template.kml") and not found:
                    raise RuntimeError("shell has no author")
                if found:
                    text = text.replace(found.group(0), "<wpml:author>PARKED</wpml:author>", 1)
                text = splice(text, body)
                if "waypointHeadingPoiPoint" in text:
                    raise RuntimeError("parked file wrote the invalid heading tag")
                ET.fromstring(text.encode("utf-8"))
                dst.writestr(item, text)
            else:
                dst.writestr(item, raw)
    info = parse_kmz(dest)
    if info["name"] != "PARKED" or info["points"] != PARKED_POINTS or info["photos"] != 0:
        raise RuntimeError("parked file did not come out as 8 empty points")
    return {
        "file": str(dest.resolve()),
        "sha256": info["sha256"],
        "points": info["points"],
        "height_m": PARKED_HEIGHT_M,
    }


def scan(job, kmz_dir, zones_path=None, shell=None, readme=None, title=None):
    kmz_dir = Path(kmz_dir)
    files = sorted(kmz_dir.glob("*.kmz"))
    if not files:
        raise SystemExit("No KMZ files in " + str(kmz_dir))
    flights = [parse_kmz(path) for path in files]
    zones = load_zones(zones_path)
    groups = {}
    for flight in flights:
        zone = nearest_zone(flight, zones)
        if zone is not None:
            number = zone.get("number")
            try:
                key = "pad-%d" % int(number)
            except (TypeError, ValueError):
                key = zone["name"]
            groups.setdefault(key, {"zone": zone, "flights": []})
            groups[key]["flights"].append(flight)
            continue
        number = pad_number(flight["name"])
        key = f"Pad {number}" if number else flight["name"]
        bucket = groups.setdefault(key, {
            "zone": {
                "name": key,
                "number": number,
                "lat": flight["lat"],
                "lon": flight["lon"],
                "ground_m": None,
            },
            "flights": [],
        })
        bucket["flights"].append(flight)
    notes = NOTES.get(job, {})
    stops = []
    for key, bucket in groups.items():
        zone = bucket["zone"]
        number = zone.get("number")
        if number is None:
            number = pad_number(zone["name"])
        ordered = sorted(bucket["flights"], key=lambda item: letter_key(item["name"]))
        stops.append({
            "id": f"pad-{number}" if number else re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-"),
            "name": zone["name"],
            "number": number or 0,
            "lat": zone["lat"],
            "lon": zone["lon"],
            "ground_m": zone.get("ground_m"),
            "note": notes.get(zone["name"], ""),
            "flights": ordered,
        })
    stops.sort(key=lambda stop: (stop["lat"], stop["lon"]))
    shell_path = Path(shell) if shell else None
    parked_dir = JOBS / job / "parked"
    if parked_dir.exists():
        for old in parked_dir.glob("*.kmz"):
            old.unlink()
    previous = None
    for stop in stops:
        if previous is None:
            stop["drive_m"] = 0
        else:
            stop["drive_m"] = round(meters(
                previous["lat"], previous["lon"], stop["lat"], stop["lon"]
            ))
        previous = stop
        parked = write_parked(
            parked_dir / f"{stop['id']}-parked.kmz",
            stop["lat"],
            stop["lon"],
            shell_path,
        )
        stop["parked"] = parked
    air_seconds = sum(flight["seconds"] for stop in stops for flight in stop["flights"])
    manifest = {
        "job": job,
        "title": title or (job[:1].upper() + job[1:]),
        "built": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "work_cards": WORK_CARDS,
        "air_minutes": round(air_seconds / 60.0, 1),
        "flights": sum(len(stop["flights"]) for stop in stops),
        "stops": stops,
    }
    out = JOBS / job
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    html = embed_html(manifest)
    (out / "book.html").write_text(html, encoding="utf-8")
    if readme:
        check_readme(manifest, Path(readme))
    return manifest


def check_readme(manifest, readme):
    text = readme.read_text(encoding="utf-8")
    pattern = re.compile(
        r"name (PAD \d+[A-Z])\..*?(\d+) waypoints, (\d+) photos, "
        r"max ([\d.]+) m above that pad, about ([\d.]+) min, ([\d.]+) km"
    )
    expected = {match.group(1): match for match in pattern.finditer(text)}
    problems = []
    for stop in manifest["stops"]:
        for flight in stop["flights"]:
            match = expected.get(flight["name"])
            if not match:
                problems.append(flight["name"] + " missing in readme")
                continue
            deltas = []
            if int(match.group(2)) != flight["points"]:
                deltas.append(f"points {flight['points']} vs {match.group(2)}")
            if int(match.group(3)) != flight["photos"]:
                deltas.append(f"photos {flight['photos']} vs {match.group(3)}")
            if abs(float(match.group(4)) - flight["max_m"]) > 0.15:
                deltas.append(f"max {flight['max_m']} vs {match.group(4)}")
            if abs(float(match.group(5)) - flight["minutes"]) > 0.2:
                deltas.append(f"min {flight['minutes']} vs {match.group(5)}")
            if abs(float(match.group(6)) - flight["km"]) > 0.05:
                deltas.append(f"km {flight['km']} vs {match.group(6)}")
            if deltas:
                problems.append(flight["name"] + " " + "; ".join(deltas))
    if problems:
        raise RuntimeError("Flight list does not match the route files. " + "; ".join(problems[:6]))


def make_rounds(manifest, card_count=None):
    count = int(card_count or manifest.get("work_cards") or WORK_CARDS)
    if count < 1:
        count = WORK_CARDS
    rounds = []
    for stop in manifest["stops"]:
        flights = stop["flights"]
        chunks = [flights[i:i + count] for i in range(0, len(flights), count)]
        for index, chunk in enumerate(chunks, start=1):
            rounds.append({
                "id": stop["id"] if len(chunks) == 1 else f"{stop['id']}-{index}",
                "part": index,
                "parts": len(chunks),
                "name": stop["name"],
                "lat": stop["lat"],
                "lon": stop["lon"],
                "ground_m": stop.get("ground_m"),
                "note": stop.get("note") or "",
                "drive_m": (stop.get("drive_m") or 0) if index == 1 else 0,
                "parked": stop["parked"],
                "flights": chunk,
            })
    return rounds


def embed_html(manifest):
    template = BOOK_TEMPLATE.read_text(encoding="utf-8")
    payload = json.dumps(manifest).replace("<", "\\u003c")
    token = '<script id="manifest" type="application/json">null</script>'
    if token not in template:
        raise RuntimeError("book.html is missing the manifest slot")
    return template.replace(token, f'<script id="manifest" type="application/json">{payload}</script>', 1)


def load_manifest(job):
    path = JOBS / job / "manifest.json"
    if not path.exists():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def load_cards():
    if not CARDS_PATH.exists():
        return None
    data = json.loads(CARDS_PATH.read_text(encoding="utf-8"))
    data["cards"] = sorted(data.get("cards") or [], key=lambda card: card["card"])
    return data


def save_cards(cards):
    CARDS_PATH.write_text(json.dumps(cards, indent=2), encoding="utf-8")


def progress_path(job):
    return JOBS / job / "progress.json"


def load_progress(job):
    path = progress_path(job)
    if not path.exists():
        return {"flown": {}, "controller_round": None, "verified": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def save_progress(job, progress):
    path = progress_path(job)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(progress, indent=2), encoding="utf-8")


def protected_reason(card):
    reason = PROTECTED.get(str(card.get("uuid", "")).upper())
    if reason and not card.get("replace_home"):
        return reason
    return None


def run_ps(action, out_file, job_file=None, pull_dir=None, timeout=180):
    command = [
        "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(PS1),
        "-Action", action,
        "-OutFile", str(out_file),
    ]
    if job_file:
        command.extend(["-JobFile", str(job_file)])
    if pull_dir:
        command.extend(["-PullDir", str(pull_dir)])
    try:
        completed = subprocess.run(
            command, capture_output=True, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            "The controller window sat too long. If a Copy or Delete window is open, click it, then try again."
        ) from exc
    if not Path(out_file).exists():
        detail = (completed.stderr or completed.stdout or b"").decode("utf-8", "replace")[:600]
        raise RuntimeError(detail or "The controller script did not answer.")
    return json.loads(Path(out_file).read_text(encoding="utf-8-sig"))


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, dict):
        return [value]
    return list(value)


def list_slots():
    temp_root = Path(tempfile.mkdtemp(prefix="flypath-rc-"))
    try:
        result = run_ps("list", temp_root / "result.json", pull_dir=temp_root / "pull", timeout=180)
        if not result.get("ok"):
            raise RuntimeError(result.get("error") or "Could not read the controller.")
        slots = []
        for item in _as_list(result.get("slots")):
            uuid = item.get("uuid")
            pulled = item.get("pulled")
            if not pulled or not Path(pulled).exists():
                slots.append({
                    "uuid": uuid,
                    "empty": True,
                    "protected": str(uuid).upper() in PROTECTED,
                    "protect_reason": PROTECTED.get(str(uuid).upper(), ""),
                })
                continue
            info = parse_kmz(pulled)
            info["file"] = ""
            info["uuid"] = uuid
            info["protected"] = str(uuid).upper() in PROTECTED
            info["protect_reason"] = PROTECTED.get(str(uuid).upper(), "")
            info["sketch"] = []
            slots.append(info)
        return slots
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)


def copy_verified(jobs, timeout=900):
    """Copy each staged UUID.kmz onto the first storage view and require a hash match.

    jobs: [{uuid, src, force}]. force deletes the old KMZ first. The Windows
    shell may show a Copy and Replace or Delete window. This waits for it.
    """
    temp_root = Path(tempfile.mkdtemp(prefix="flypath-rc-copy-"))
    stage = temp_root / "stage"
    pull = temp_root / "pull"
    stage.mkdir()
    pull.mkdir()
    payload = []
    try:
        for job in jobs:
            uuid = job["uuid"]
            staged = stage / f"{uuid}.kmz"
            shutil.copyfile(job["src"], staged)
            payload.append({
                "uuid": uuid,
                "staged": str(staged),
                "force": bool(job.get("force")),
            })
        job_file = temp_root / "jobs.json"
        job_file.write_text(json.dumps({"jobs": payload}), encoding="utf-8")
        result = run_ps("copy", temp_root / "result.json", job_file=job_file, pull_dir=pull, timeout=timeout)
        if not result.get("ok"):
            raise RuntimeError(result.get("error") or "Copy failed.")
        by_uuid = {item["uuid"]: item for item in _as_list(result.get("results"))}
        checked = []
        for job in jobs:
            item = by_uuid.get(job["uuid"])
            pulled = Path(item["pulled"]) if item and item.get("pulled") else None
            source_sha = sha256_file(job["src"])
            pulled_sha = sha256_file(pulled) if pulled and pulled.exists() else ""
            checked.append({
                "uuid": job["uuid"],
                "match": pulled_sha.lower() == source_sha.lower() and bool(pulled_sha),
                "sha256": pulled_sha,
                "bytes": item.get("bytes") if item else None,
            })
        return checked
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)


def print_plan(manifest):
    rounds = make_rounds(manifest, WORK_CARDS)
    print(
        f"{manifest['title']}: {manifest['flights']} flights, "
        f"{len(manifest['stops'])} pads, {manifest['air_minutes']} min, "
        f"{len(rounds)} loads on {WORK_CARDS} cards"
    )
    for index, item in enumerate(rounds, start=1):
        names = ", ".join(
            f"{flight['name']} {flight['minutes']}m/{flight['points']}pt" for flight in item["flights"]
        )
        parked = WORK_CARDS - len(item["flights"])
        drive = f", {item['drive_m']} m from the previous pad" if item["drive_m"] else ""
        extra = f", {parked} parked" if parked else ""
        print(f"  {index}. {item['name']}{drive}{extra}: {names}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["scan"])
    parser.add_argument("--job", default=os.environ.get("FLYPATH_JOB") or "survey")
    parser.add_argument("--kmz", required=True)
    parser.add_argument("--zones", default="")
    parser.add_argument("--shell", default="")
    parser.add_argument("--readme", default="")
    args = parser.parse_args()
    manifest = scan(
        args.job,
        args.kmz,
        args.zones or None,
        args.shell or None,
        args.readme or None,
    )
    print_plan(manifest)


if __name__ == "__main__":
    main()
