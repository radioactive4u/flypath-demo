"""Local field book. Bind is 127.0.0.1 only. Nothing is copied until Load is confirmed.

The flight kit is planned in a separate Python process. This server does not
import the planner.
"""

import argparse
import io
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import zipfile
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import field_book

HOST = "127.0.0.1"
PORT = 8766
DEFAULT_JOB = "survey"
BUSY = threading.Lock()
PLAN_LOCK = threading.Lock()
FLYPATH = Path(os.environ.get("FLYPATH_ROOT") or Path(__file__).resolve().parent.parent)
SURVEYS = FLYPATH / "surveys"
PLAN_SCRIPT = FLYPATH / "plan_survey.py"
MAX_KIT_BYTES = 250 * 1024 * 1024
JOB_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
KIT_FILES = ("dem_clip.tif", "dsm_clip.tif", "survey_area.geojson", "takeoff_zones.geojson")
KIT_OPTIONAL = ("report.json",)
ORDERS = FLYPATH / "field-book" / "orders"
ORDER_RE = re.compile(r"^[0-9]{8}-[0-9]{6}-[0-9a-f]{6}$")
PRICES = {"land-sheet": 49, "listing-flight": 149}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def clean_job(raw):
    text = str(raw or "").strip().lower()
    if not JOB_RE.match(text):
        raise ValueError("That job name is not valid.")
    return text


def job_from_path(path):
    raw = (parse_qs(urlparse(path).query).get("job") or [None])[0]
    if raw is None or str(raw).strip() == "":
        return DEFAULT_JOB
    return clean_job(raw)


def state(job):
    try:
        manifest = field_book.load_manifest(job)
    except FileNotFoundError:
        return {"ok": False, "error": "No field book for that town yet. Build the flight kit first."}
    cards = field_book.load_cards()
    count = len(cards["cards"]) if cards and cards.get("cards") else None
    return {
        "ok": True,
        "manifest": manifest,
        "cards": cards,
        "progress": field_book.load_progress(job),
        "rounds": field_book.make_rounds(manifest, count),
    }


def round_by_id(rounds, round_id):
    for item in rounds:
        if item["id"] == round_id:
            return item
    return None


def earlier_unflown(rounds, round_id, progress):
    flown = progress.get("flown") or {}
    names = []
    for item in rounds:
        if item["id"] == round_id:
            break
        for flight in item["flights"]:
            if flight["name"] not in flown:
                names.append(flight["name"])
    return names


def jobs_for(item, cards):
    work = cards["cards"]
    if len(item["flights"]) > len(work):
        raise RuntimeError("This stop has more flights than locked cards.")
    jobs = []
    for index, flight in enumerate(item["flights"]):
        card = work[index]
        reason = field_book.protected_reason(card)
        if reason:
            raise RuntimeError(reason)
        jobs.append({
            "card": card["card"],
            "uuid": card["uuid"],
            "src": flight["file"],
            "label": flight["name"],
            "points": flight["points"],
            "parked": False,
            "sha256": flight["sha256"],
        })
    parked = item["parked"]
    for card in work[len(item["flights"]):]:
        reason = field_book.protected_reason(card)
        if reason:
            raise RuntimeError(reason)
        jobs.append({
            "card": card["card"],
            "uuid": card["uuid"],
            "src": parked["file"],
            "label": "PARKED",
            "points": parked["points"],
            "parked": True,
            "sha256": parked["sha256"],
        })
    return jobs


def describe(jobs, slots):
    by_uuid = {slot.get("uuid"): slot for slot in slots}
    plan = []
    for job in jobs:
        current = by_uuid.get(job["uuid"]) or {}
        plan.append({
            "card": job["card"],
            "uuid": job["uuid"],
            "put": job["label"],
            "points": job["points"],
            "parked": job["parked"],
            "now_points": current.get("points"),
            "now_author": current.get("name") or "",
            "already": (current.get("sha256") or "").lower() == job["sha256"].lower(),
        })
    return plan


def do_load(body, job):
    cards = field_book.load_cards()
    if not cards or not cards.get("cards"):
        return {"ok": False, "error": "Lock the four work cards first. Nothing was copied."}
    try:
        manifest = field_book.load_manifest(job)
    except FileNotFoundError:
        return {"ok": False, "error": "No field book for that town yet. Build the flight kit first."}
    rounds = field_book.make_rounds(manifest, len(cards["cards"]))
    item = round_by_id(rounds, body.get("round_id"))
    if item is None:
        return {"ok": False, "error": "That stop is not in this job."}
    progress = field_book.load_progress(job)
    pending = earlier_unflown(rounds, item["id"], progress)
    try:
        jobs = jobs_for(item, cards)
    except RuntimeError as exc:
        return {"ok": False, "error": str(exc)}
    if not BUSY.acquire(blocking=False):
        return {"ok": False, "error": "A controller transfer is already running."}
    try:
        try:
            slots = field_book.list_slots()
        except RuntimeError as exc:
            return {"ok": False, "error": str(exc)}
        plan = describe(jobs, slots)
        if not body.get("commit"):
            return {
                "ok": True,
                "commit": False,
                "plan": plan,
                "unflown_before": pending,
                "round_id": item["id"],
            }
        if pending and not body.get("allow_unflown"):
            return {
                "ok": False,
                "need_confirm": True,
                "error": "Earlier flights are not marked flown. Loading this stop replaces whatever is on the work cards.",
                "unflown_before": pending,
                "plan": plan,
            }
        try:
            checked = field_book.copy_verified(jobs)
        except RuntimeError as exc:
            return {"ok": False, "error": str(exc), "plan": plan}
        by_uuid = {row["uuid"]: row for row in checked}
        bad = []
        verified = {}
        for job in jobs:
            row = by_uuid.get(job["uuid"]) or {"match": False}
            if not row.get("match"):
                bad.append(job["card"])
                continue
            verified[str(job["card"])] = {
                "label": job["label"],
                "sha256": row["sha256"],
                "points": job["points"],
            }
        if bad:
            return {
                "ok": False,
                "error": "Card " + ", ".join(str(card) for card in bad) + " did not match after the copy. Do not fly. Load this stop again.",
                "verified": verified,
            }
        fresh = field_book.load_progress(job)
        fresh["controller_round"] = item["id"]
        fresh["verified"] = verified
        fresh["loaded_at"] = now()
        field_book.save_progress(job, fresh)
        return {"ok": True, "commit": True, "verified": verified, "round_id": item["id"]}
    finally:
        BUSY.release()


def do_calibrate(body):
    requested = body.get("cards") or []
    if not requested:
        return {"ok": False, "error": "Pick a controller folder for each work card."}
    if not BUSY.acquire(blocking=False):
        return {"ok": False, "error": "A controller transfer is already running."}
    try:
        try:
            slots = field_book.list_slots()
        except RuntimeError as exc:
            return {"ok": False, "error": str(exc)}
        by_uuid = {slot.get("uuid"): slot for slot in slots}
        locked = []
        seen = set()
        numbers = []
        for item in requested:
            number = int(item.get("card"))
            uuid = str(item.get("uuid") or "")
            numbers.append(number)
            if uuid in seen:
                return {"ok": False, "error": "Two cards cannot share one folder."}
            seen.add(uuid)
            slot = by_uuid.get(uuid)
            if slot is None:
                return {"ok": False, "error": "That folder is not on the controller: " + uuid}
            card = {
                "card": number,
                "uuid": uuid,
                "replace_home": bool(item.get("replace_home")),
                "fingerprint_points": slot.get("points"),
                "fingerprint_author": slot.get("name") or "",
            }
            reason = field_book.protected_reason(card)
            if reason:
                return {"ok": False, "error": reason}
            locked.append(card)
        numbers.sort()
        if numbers != list(range(1, len(numbers) + 1)):
            return {"ok": False, "error": "Number the work cards 1, 2, 3, and so on, with none missing."}
        if len(locked) > 16:
            return {"ok": False, "error": "Lock 16 work cards at most."}
        record = {"locked_at": now(), "cards": sorted(locked, key=lambda card: card["card"])}
        field_book.save_cards(record)
        return {"ok": True, "cards": record}
    finally:
        BUSY.release()


def do_flown(body, job):
    name = str(body.get("name") or "")
    if not name or name == "PARKED":
        return {"ok": False, "error": "No flight name."}
    progress = field_book.load_progress(job)
    flown = progress.setdefault("flown", {})
    if body.get("flown"):
        flown[name] = now()
    else:
        flown.pop(name, None)
    field_book.save_progress(job, progress)
    return {"ok": True, "progress": progress}


class KitError(Exception):
    def __init__(self, message, code=400):
        super().__init__(message)
        self.code = code


def slugify(name):
    text = re.sub(r"[^a-z0-9]+", "-", str(name or "").lower()).strip("-")
    return text[:40].strip("-")


def kit_name(handler):
    query = parse_qs(urlparse(handler.path).query)
    raw = (query.get("name") or [None])[0]
    if not raw:
        raw = handler.headers.get("X-FlyPath-Name")
    text = " ".join(str(raw or "").replace("\x00", " ").split())
    if not text:
        raise KitError("Name the survey before building the kit.")
    return text[:80]


def assert_survey_dest(path):
    path = path.resolve()
    root = SURVEYS.resolve()
    if path != root and root not in path.parents:
        raise KitError("Refusing to write outside the surveys folder.")
    return path


def read_kit_body(handler):
    length = int(handler.headers.get("Content-Length") or 0)
    if length <= 0:
        raise KitError("The survey zip was empty.")
    if length > MAX_KIT_BYTES:
        raise KitError("The survey zip is over 250 MB.")
    return handler.rfile.read(length)


def unpack_survey(blob, dest):
    try:
        archive = zipfile.ZipFile(io.BytesIO(blob))
    except zipfile.BadZipFile as exc:
        raise KitError("That download is not a survey zip.") from exc
    with archive:
        found = {}
        for info in archive.infolist():
            parts = Path(info.filename).parts
            if not parts or info.is_dir() or ".." in parts:
                continue
            if parts[0].startswith("/") or parts[0].startswith("\\"):
                continue
            name = Path(info.filename).name
            if name in KIT_FILES or name in KIT_OPTIONAL:
                if name in found:
                    continue
                if info.file_size > 80 * 1024 * 1024:
                    raise KitError(name + " is too large.")
                found[name] = info
        missing = [name for name in KIT_FILES if name not in found]
        if missing:
            raise KitError("The survey zip needs the canopy grid. Missing " + ", ".join(missing) + ".")
        for name, info in found.items():
            target = dest / name
            with archive.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)


def prepare_zones(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise KitError("takeoff_zones.geojson could not be read.") from exc
    features = data.get("features") or []
    if not features:
        raise KitError("Mark at least one numbered takeoff pad.")
    seen = set()
    names = []
    for feature in features:
        props = feature.setdefault("properties", {})
        if props.get("for_every_flight") or props.get("flight") is None:
            raise KitError("Number every pad. A pad set for every flight cannot be planned.")
        try:
            number = int(props["flight"])
        except (TypeError, ValueError) as exc:
            raise KitError("Each pad needs a flight number.") from exc
        if number < 1 or number > 99:
            raise KitError("Pad numbers start at 1.")
        if number in seen:
            raise KitError("Two pads share flight number %s." % number)
        seen.add(number)
        if (props.get("role") or "both") == "land":
            raise KitError(
                "Pad %s is land only. Each kit pad is where that flight takes off and lands." % number
            )
        if props.get("elevation_m") is None:
            raise KitError("Pad %s has no ground elevation. Load the DEM and drop the pad on it." % number)
        name = " ".join(str(props.get("name") or "").split()) or ("Pad %s" % number)
        props["name"] = name
        props["flight"] = number
        names.append(name)
    if len(set(names)) != len(names):
        for feature in features:
            props = feature["properties"]
            props["name"] = "Pad %s" % props["flight"]
    path.write_text(json.dumps(data), encoding="utf-8")


def run_planner(root, title, prefix):
    try:
        proc = subprocess.run(
            [sys.executable, str(PLAN_SCRIPT), "--root", str(root), "--title", title, "--prefix", prefix],
            cwd=str(FLYPATH),
            capture_output=True,
            text=True,
            timeout=1800,
        )
    except subprocess.TimeoutExpired as exc:
        raise KitError("Planning took more than 30 minutes and was stopped.", 500) from exc
    if proc.returncode != 0:
        text = ((proc.stderr or "") + "\n" + (proc.stdout or "")).strip()
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        message = " ".join(lines[-8:])[:800] or "Planning failed."
        code = 500 if "Traceback" in text else 400
        raise KitError(message, code)


def kit_bat(slug):
    return (
        "@echo off\r\n"
        "cd /d \"%~dp0field-book\"\r\n"
        "set \"PY=python\"\r\n"
        "start \"FlyPath field book\" \"%PY%\" \"%~dp0field-book\\field_server.py\" --job " + slug + "\r\n"
        "ping -n 3 127.0.0.1 >nul\r\n"
        "start \"\" \"http://127.0.0.1:8766/?job=" + slug + "\"\r\n"
    )


def kit_readme(title, slug, area=False):
    if area:
        body = (
            "Survey grid for the drawn area. Double-click Field Book.bat.\r\n"
            "Each file takes off and lands on the pad named in that file. Heights\r\n"
            "are relative to that spot. A pad can have more than one file.\r\n"
            "flights\\README.txt lists the flights. Set the camera to 50 MP and 4:3.\r\n"
        )
    else:
        body = (
            "Listing flight for one property. Double-click Field Book.bat.\r\n"
            "Take off only from the numbered pad in the file you load. Heights are\r\n"
            "relative to that spot. This kit uses one pad.\r\n"
            "flights\\SHOT-CARD.txt names the stills. Set the camera to 50 MP and 4:3.\r\n"
        )
    return (
        title + "\r\n\r\n"
        + body
        + "The field book works with the laptop offline. flight-plan.html is the map\r\n"
        "for review at home, and that page needs a connection for the photo tiles.\r\n"
        "Nothing in this zip is copied to the controller until you press Load.\r\n"
        "Job folder: " + slug + "\r\n"
    )


def _clean_line(value, limit):
    return " ".join(str(value or "").split())[:limit]


def record_order(body):
    """Store one property order. This does not take payment."""
    if not isinstance(body, dict):
        raise KitError("The order could not be read.")
    operator = _clean_line(body.get("operator"), 80)
    if len(operator) < 2:
        raise KitError("Enter the operator's name.")
    sku = str(body.get("sku") or "")
    if sku not in PRICES:
        raise KitError("The order has to be a land sheet or a listing flight.")
    raw_pids = body.get("pids")
    if not isinstance(raw_pids, list) or not raw_pids:
        raise KitError("The order needs the PIDs on this property.")
    pids = []
    for item in raw_pids[:40]:
        text = _clean_line(item, 80)
        if text:
            pids.append(text)
    if not pids:
        raise KitError("The order needs the PIDs on this property.")
    email = _clean_line(body.get("email"), 120)
    if email and "@" not in email:
        raise KitError("The email address is missing the @.")
    area = body.get("area_ha")
    if area is not None:
        try:
            area = round(float(area), 3)
        except (TypeError, ValueError):
            area = None
    order = {
        "created": now(),
        "operator": operator,
        "email": email,
        "sku": sku,
        "price_cad": PRICES[sku],
        "payment": "not taken",
        "pids": pids,
        "region": _clean_line(body.get("region"), 120),
        "area_ha": area,
        "nadir": bool(body.get("nadir")),
        "title": _clean_line(body.get("title"), 80) or "Property",
        "photos": "waiting",
        "hosted_link": "",
    }
    ORDERS.mkdir(parents=True, exist_ok=True)
    identifier = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3)
    if not ORDER_RE.match(identifier):
        raise KitError("Could not name the order.", 500)
    folder = ORDERS / identifier
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "photos").mkdir()
    (folder / "order.json").write_text(json.dumps(order, indent=2), encoding="utf-8")
    (folder / "CHECKLIST.txt").write_text(
        "Hand process after the JPEGs are in the photos folder.\n"
        "Reject water that smears, thin trees, missed overlap, and night frames.\n"
        "Reprocess once if the splat misses the house.\n"
        "A crashed flight or a missed pad is a new capture, not a free reprocess.\n"
        "Host the tiled scene, not a raw PLY.\n"
        "Write the hosted link in link.txt after the scene has passed a look.\n"
        "The public viewer stays on the stand-in until that look.\n",
        encoding="utf-8",
    )
    return {
        "ok": True,
        "id": identifier,
        "price_cad": PRICES[sku],
        "payment": "not taken",
        "photos_dir": str(folder / "photos"),
    }


def mark_photos(body):
    """Note that JPEGs are in the order folder. Does not train a splat."""
    if not isinstance(body, dict):
        raise KitError("The intake could not be read.")
    identifier = str(body.get("id") or "")
    if not ORDER_RE.match(identifier):
        raise KitError("That order id is not valid.")
    folder = ORDERS / identifier
    order_path = folder / "order.json"
    photos = folder / "photos"
    if not order_path.is_file() or not photos.is_dir():
        raise KitError("That order is not on this machine.", 404)
    frames = [
        path for path in photos.iterdir()
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg"}
    ]
    if not frames:
        raise KitError("Copy the JPEGs into this order's photos folder first.")
    payload = json.loads(order_path.read_text(encoding="utf-8"))
    payload["photos"] = "ready"
    payload["photo_count"] = len(frames)
    payload["photos_ready"] = now()
    order_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return {
        "ok": True,
        "id": identifier,
        "photo_count": len(frames),
        "photos": "ready",
        "hosted_link": "",
    }


def survey_is_area(root):
    path = root / "report.json"
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return data.get("survey_kind") == "area"


def pack_kit(slug, title, survey_root):
    buf = io.BytesIO()
    book = FLYPATH / "field-book"
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as dst:
        dst.write(survey_root / "flight-plan.html", "flight-plan.html")
        flights = survey_root / "flights"
        for path in sorted(flights.iterdir()):
            if path.suffix.lower() in {".kmz", ".txt"} and path.is_file():
                dst.write(path, "flights/" + path.name)
        for name in ("field_book.py", "field_server.py", "rc_mtp.ps1", "book.html"):
            dst.write(book / name, "field-book/" + name)
        cards = book / "cards.json"
        if cards.is_file():
            dst.write(cards, "field-book/cards.json")
        job = book / "jobs" / slug
        for path in job.rglob("*"):
            if path.is_file():
                dst.write(path, "field-book/" + path.relative_to(book).as_posix())
        dst.writestr("Field Book.bat", kit_bat(slug))
        dst.writestr("README.txt", kit_readme(title, slug, survey_is_area(survey_root)))
    return buf.getvalue()


def build_kit(title, blob):
    slug = slugify(title)
    if not slug:
        raise KitError("That name is not valid.")
    SURVEYS.mkdir(parents=True, exist_ok=True)
    staging = assert_survey_dest(SURVEYS / (slug + ".building"))
    final = assert_survey_dest(SURVEYS / slug)
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    try:
        unpack_survey(blob, staging)
        prepare_zones(staging / "takeoff_zones.geojson")
        area = staging / "survey_area.geojson"
        try:
            collection = json.loads(area.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise KitError("survey_area.geojson could not be read.") from exc
        if not collection.get("features"):
            raise KitError("The survey area is empty.")
        run_planner(staging, title, title)
        flights = staging / "flights"
        if not any(flights.glob("*.kmz")):
            raise KitError("The planner wrote no flights.", 500)
        field_book.scan(
            slug,
            flights,
            staging / "takeoff_zones.geojson",
            readme=flights / "README.txt",
            title=title,
        )
        if final.exists():
            shutil.rmtree(final)
        staging.rename(final)
        staging = None
        field_book.scan(
            slug,
            final / "flights",
            final / "takeoff_zones.geojson",
            readme=final / "flights" / "README.txt",
            title=title,
        )
        payload = pack_kit(slug, title, final)
    except KitError:
        raise
    except Exception as exc:
        raise KitError(str(exc), 500) from exc
    finally:
        if staging is not None and staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
    print("kit", slug, "bytes", len(payload), flush=True)
    return payload


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))

    def send_bytes(self, code, content_type, body):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-FlyPath-Name")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        return data

    def send_json(self, payload, code=200):
        data = self.send_bytes(code, "application/json; charset=utf-8", json.dumps(payload))
        self.wfile.write(data)

    def do_OPTIONS(self):
        data = self.send_bytes(204, "text/plain", b"")
        self.wfile.write(data)

    def read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 2_000_000:
            raise ValueError("Request is too large.")
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        path = urlparse(self.path).path
        try:
            job = job_from_path(self.path)
            if path == "/api/state":
                self.send_json(state(job))
                return
            if path == "/api/slots":
                if not BUSY.acquire(blocking=False):
                    self.send_json({"ok": False, "error": "A controller transfer is already running."})
                    return
                try:
                    slots = field_book.list_slots()
                except RuntimeError as exc:
                    self.send_json({"ok": False, "error": str(exc)})
                    return
                finally:
                    BUSY.release()
                self.send_json({"ok": True, "slots": slots})
                return
            if path != "/":
                self.send_json({"ok": False, "error": "Not found."}, 404)
                return
            try:
                manifest = field_book.load_manifest(job)
            except FileNotFoundError:
                self.send_json({"ok": False, "error": "No field book for that town yet. Build the flight kit first."}, 404)
                return
            html = field_book.embed_html(manifest)
            data = self.send_bytes(200, "text/html; charset=utf-8", html)
            self.wfile.write(data)
        except ValueError as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)
        except Exception as exc:
            self.send_json({"ok": False, "error": str(exc)}, 500)

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/kit":
            self.handle_kit()
            return
        if path == "/api/order":
            self.handle_order()
            return
        if path == "/api/intake":
            self.handle_intake()
            return
        try:
            body = self.read_json()
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)
            return
        try:
            job = job_from_path(self.path)
            if path == "/api/load":
                self.send_json(do_load(body, job))
                return
            if path == "/api/calibrate":
                self.send_json(do_calibrate(body))
                return
            if path == "/api/flown":
                self.send_json(do_flown(body, job))
                return
            self.send_json({"ok": False, "error": "Not found."}, 404)
        except ValueError as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)
        except Exception as exc:
            self.send_json({"ok": False, "error": str(exc)}, 500)

    def handle_kit(self):
        try:
            blob = read_kit_body(self)
            title = kit_name(self)
        except KitError as exc:
            self.send_json({"ok": False, "error": str(exc)}, exc.code)
            return
        except Exception as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)
            return
        if not PLAN_LOCK.acquire(blocking=False):
            self.send_json({"ok": False, "error": "A flight kit is already being built. Leave this page open."}, 409)
            return
        try:
            try:
                payload = build_kit(title, blob)
            except KitError as exc:
                self.send_json({"ok": False, "error": str(exc)}, exc.code)
                return
            except Exception as exc:
                self.send_json({"ok": False, "error": str(exc)}, 500)
                return
        finally:
            PLAN_LOCK.release()
        data = self.send_bytes(200, "application/zip", payload)
        self.wfile.write(data)

    def handle_order(self):
        try:
            body = self.read_json()
            self.send_json(record_order(body))
        except KitError as exc:
            self.send_json({"ok": False, "error": str(exc)}, exc.code)
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)
        except Exception as exc:
            self.send_json({"ok": False, "error": str(exc)}, 500)

    def handle_intake(self):
        try:
            body = self.read_json()
            self.send_json(mark_photos(body))
        except KitError as exc:
            self.send_json({"ok": False, "error": str(exc)}, exc.code)
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json({"ok": False, "error": str(exc)}, 400)
        except Exception as exc:
            self.send_json({"ok": False, "error": str(exc)}, 500)


def main():
    global DEFAULT_JOB
    parser = argparse.ArgumentParser()
    parser.add_argument("--job", default=os.environ.get("FLYPATH_JOB") or "survey")
    args = parser.parse_args()
    try:
        DEFAULT_JOB = clean_job(args.job)
    except ValueError:
        print("Job name is not valid: " + str(args.job))
        return
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError as exc:
        print("Field book is already running at http://%s:%s/ (%s)" % (HOST, PORT, exc))
        return
    shown = "http://%s:%s/?job=%s" % (HOST, PORT, DEFAULT_JOB)
    print("Field book at " + shown)
    print("Leave this window open. Closing it stops Load and the flight kit.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
