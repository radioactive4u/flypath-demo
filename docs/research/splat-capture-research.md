# Gaussian Splatting drone capture research (Mini 5 Pro, 12 MP stills)

Two reports compiled on 1 Nov 2026 for Gaussian Splatting (3DGS) capture with a DJI Mini 5 Pro shooting 12 MP stills (no video), for Kaslo paired with 1 m BC LiDAR, are combined here. Part 1 is the stills-only capture plan: the settings card, the timing research, the §1.8 limits table with its verified and unverified markings, the stop-per-photo timing model, and the calculation tables. Part 2 is the forum and vendor survey of preferred capture settings, including the signed-in Reddit findings. Citations, URLs, numbers and unverified markers are kept as written. The plan's calculator is [`docs/research/tools/mini5pro_capture_calc.py`](tools/mini5pro_capture_calc.py). The companion weekly digest is [`2026-10-31-lidar-aviation-digest.md`](2026-10-31-lidar-aviation-digest.md).

## Contents

- [Part 1. DJI Mini 5 Pro: 12 MP stills-only capture plan for 3DGS + BC LiDAR (Kaslo)](#part-1)
  - [0. Settings card (print this)](#p1-1)
  - [1. Timing research (what the sources say)](#p1-2)
    - [1.1 Minimum Timed Shot interval](#p1-3)
    - [1.2 Single-shot write and recovery time](#p1-4)
    - [1.3 Burst and buffer](#p1-5)
    - [1.4 Waypoints in DJI Fly](#p1-6)
    - [1.5 Hover-and-shoot time per waypoint (12 MP)](#p1-7)
    - [1.6 microSD speed class](#p1-8)
    - [1.7 Flight time per battery](#p1-9)
    - [1.8 Limits: waypoints, photos, storage, resume](#p1-10)
  - [2. Calculations](#p1-11)
    - [2.1 Geometry and moving-capture limits (12 MP, 2 s)](#p1-12)
    - [2.2 Key result: skew does not depend on altitude \[D\]](#p1-13)
    - [2.3 Orbits](#p1-14)
    - [2.4 Worked example: ~200 × 200 m Kaslo block](#p1-15)
  - [3. Sources (retrieved 1 Nov 2026 unless dated)](#p1-16)
- [Part 2. Drone → 3D Gaussian Splatting: preferred capture settings — forum & vendor survey](#part-2)
  - [How to read this](#p2-1)
  - [1. Consensus settings table](#p2-2)
  - [2. Points of disagreement](#p2-3)
  - [3. Mini 5 Pro-specific notes and automation apps](#p2-4)
    - [Hard facts about the platform](#p2-5)
    - [Planners that output DJI Fly KMZ for the Mini 5 Pro](#p2-6)
  - [4. Revised field checklist — Lucas / Mini 5 Pro / Kaslo](#p2-7)
  - [5. Sources (retrieved 1 Nov 2026 unless noted; post or page dates in brackets)](#p2-8)

---

<a id="part-1"></a>

# Part 1. DJI Mini 5 Pro: 12 MP stills-only capture plan for 3DGS + BC LiDAR (Kaslo)

**Compiled:** Sun 1 Nov 2026, ~15:55–16:15 MT (America/Edmonton), by Grok Bot. This plan builds on [Part 2](#part-2) of this document.
**Calculator:** [`docs/research/tools/mini5pro_capture_calc.py`](tools/mini5pro_capture_calc.py) (run with `-h` for options). Every number marked **[D]** is derived by me, either from that script or from the formulas in §2.
**Labels:** **[A]** marks an anecdote (a single forum user). **[ASSUMPTION]** marks a value I could not find published.

---

<a id="p1-1"></a>

## 0. Settings card (print this)

| Item | Setting | Basis |
|---|---|---|
| **Photo size** | **12 MP (4096×3072, 4:3)** | Lucas's choice. The 12 MP Timed Shot goes down to 2 s; 50 MP only goes down to 5 s (DJI spec). |
| **Format** | **Stop-per-photo waypoint missions (recommended): JPEG+RAW.** The hover hides the write time. **Moving Timed-Shot grids: JPEG only**, unless your DJI Fly build offers 2 s with RAW on (check the menu, then check EXIF timestamps). | DroneTM: *"You must use 12MP JPEG to allow 2 second photo interval."* MavicMapper lists 2 s for both JPG and RAW on the Mini 5 Pro, but calls these "planning values". This conflict is unresolved (§1). |
| **Mode** | **Pro (M) mode, full manual exposure.** This also turns off SmartPhoto, which merges several frames. | DJI manual: SmartPhoto *"needs to take multiple shots continuously"* and Pro mode disables the HDR effect. |
| **Shutter** | Moving: **1/1000 s** (1/2000 in bright sun). Stop-per-photo: ≥1/250–1/500 s is enough (Skyplanr: 1/100 s or faster when hovering). | Forum survey consensus (9 sources); [Skyplanr](https://skyplanr.com/guides/dji-fly-mapping) |
| **ISO** | 100–400; go up to 800 before slowing the shutter. The 12 MP mode allows ISO up to 6400. | DJI spec; survey |
| **Aperture** | Fixed f/1.8 (nothing to set) | DJI spec |
| **White balance** | Fixed (a daylight or cloudy preset, or a fixed K value). Never Auto. | Survey (4 sources) |
| **Focus** | Tap to focus once on the ground at mission altitude, then switch to MF and leave it. Avoid refocusing on every shot. | Survey (3 sources). DJI manual: AF may fail *"When the aircraft/gimbal is moving fast"*. |
| **Interval (moving)** | **2 s** (the binding minimum). Start it by hand at the first grid waypoint and stop it at the last. | DJI spec; [DroneTM](https://docs.drone.hotosm.org/manuals/dji/dji-fly/); Litchi forum |
| **Overlap** | Nadir and oblique grids: **80/70** for a standard job, **85/80** for difficult texture (trees, roofs). Orbits: ≥36 photos per ring (~10° steps). | Survey |
| **Capture mode** | **Default: stop-per-photo waypoints.** At the 2 s interval, moving capture always gives **≥4.6–6.1 px rolling-shutter skew [D]**, at any altitude (§2.2). Moving capture is only acceptable with RS compensation in processing (Metashape, Pix4D, ODM). | §2.2 |
| **Speed (moving, if used)** | The table in §2.1 gives the cap. At **60 m: ≤6.5 m/s (80 % front) / ≤4.9 m/s (85 % front) [D]**. Recommended is ~4–5 m/s with RS correction on. | [D] |
| **Patterns** | Nadir grid at 60 m, plus two crossed oblique grids (gimbal −45° to −60°), plus 3 orbit rings at 2–3 heights. | Brief; survey |
| **Card** | A DJI-listed **A2 V30** microSDXC, 128–256 GB: **Lexar Silver Plus** or **Kingston Canvas Go! Plus**. Format it in the drone before the day. Internal storage (42 GB) is the fallback. | [DJI spec](https://www.dji.com/mini-5-pro/specs) |
| **Battery plan** | Standard battery: plan **~17 min of capture per pack** (20 min usable minus ~3 min for take-off, climb and return). Plus battery: ~30 min of capture. Land at ≥25–30 %. 12 MP stop-per-photo ≈ 6.6 s per photo at 60 m (the old 6 s/stop figure is the 50 MP case), so a standard pack holds **~150 stops**. | §1.5, §1.7 |
| **Limits** | **≤200 waypoints (= photos) per stop-per-photo mission.** No photo cap for Timed Shot. No auto-resume after a battery swap: set Start Point by hand, or pre-split missions per battery. The file counter rolls at 0999. | §1.8 |

---

<a id="p1-2"></a>

## 1. Timing research (what the sources say)

<a id="p1-3"></a>

### 1.1 Minimum Timed Shot interval

- **DJI spec (official):** *"Timed: 12 MP, 2/3/5/7/10/15/20/30/60 s; 50 MP, 5/7/10/15/20/30/60 s"*. The spec does **not** break this down by JPEG vs RAW ([dji.com/mini-5-pro/specs](https://www.dji.com/mini-5-pro/specs), fetched 1 Nov 2026; same text on [DJI Finland support](https://www.dji.com/fi/support/product/mini-5-pro)).
- **The DJI user manual (v1.0, 2025.09)** gives no interval table. Its Waypoint and Hyperlapse sections give no minimum interval either (I downloaded the [PDF](https://prod-pim.s3.pl-waw.scw.cloud/product-manuals/DJI_Mini_5_Pro_User_Manual_EN.pdf) and searched it).
- **JPEG vs RAW (conflict):**
  - [DroneTM DJI Fly guide](https://docs.drone.hotosm.org/manuals/dji/dji-fly/): *"You must use 12MP JPEG to allow 2 second photo interval."* This is a generic guide for DJI Fly drones (Mini 4 Pro and 5 Pro).
  - [MavicMapper Mini 5 Pro page](https://www.mavicmapper.jk4u.net/drones/dji-mini-5-pro/): "Min. interval JPG / RAW … 2 s / 2 s" at 12 MP and 5 s / 5 s at 50 MP. It labels these as "planning values" from the planner's own tables.
  - Precedent [A]: on the Mavic 2 Pro (an older model), a MavicPilots user found *"If you have RAW enabled, the lowest cycle is 5 seconds"* in Timed mode, while Hyperlapse allowed 2 s RAW ([thread](https://mavicpilots.com/threads/shortest-photo-interval-available.93192/)).
  - **Resolution:** this is not settled from public sources. **Plan on 2 s as JPEG only** for moving grids. Before Kaslo, a two-minute bench test settles it: set JPEG+RAW, open Timed, see whether 2 s is offered, shoot 30 frames, and diff the EXIF `DateTimeOriginal` values.
  - **GitHub (DroneTM issue #612) [A]:** a user first said the Mini 5 Pro's *"shortest interval of 5s"*. A maintainer corrected this: *"Only in the 50MP mode, in 12MP mode you can go down to 2s intervals."* ([hotosm/drone-tm#612](https://github.com/hotosm/drone-tm/issues/612), 22 Apr 2026). **This resolves the "2 s vs 5 s" confusion: 5 s applies only to 50 MP.**

<a id="p1-4"></a>

### 1.2 Single-shot write and recovery time

- **Not published** by DJI, and I found no Mini 5 Pro measurement.
- Bounds you can rely on:
  - (a) Timed Shot at 2 s works at 12 MP, so the camera finishes a 12 MP JPEG in ≤2 s, sustained [D].
  - (b) Single Shot uses **SmartPhoto by default**, which takes *"multiple shots continuously for image synthesis"* (DJI manual). In Pro mode this is off, so single shots are quicker and are not merged frames.
- VicVideoPic [A] says the Mini 5 Pro *"has a faster buffer"* than earlier lightweight models, allowing a 1 s shutter in 2 s hyperlapses ([vicvideopic](https://vicvideopic.com/dji-mini-5-pro-time-lapse-and-hyperlapse-tutorial/)). That is qualitative only.
- **[ASSUMPTION] for waypoint "Take Photo":** ~1 s for the shot itself plus ~1 s of hover margin. That is why I set the waypoint hover to 1–2 s (§1.4).

<a id="p1-5"></a>

### 1.3 Burst and buffer

- Burst: *"12 MP, 3/5/7 frames; 50 MP, 3/5 frames"*. AEB is the same, at 0.7 EV (DJI spec). No buffer depth or frame rate is published.
- Burst is not useful for mapping, because frames come in clumps rather than at even spacing.

<a id="p1-6"></a>

### 1.4 Waypoints in DJI Fly

- **Per-waypoint camera action: yes.** The DJI manual says the aircraft will *"complete the preset camera actions"*, and *"If Camera Action is set to None, the aircraft will only automatically fly"*. Uplink Imaging (Oct 2026): *"For each point, choose a camera action"* ([Uplink](https://www.uplinkimaging.com/pages/mini-5-pro-waypoints)). A waypoint can also have a hover time; a YouTube tutorial sets 15 s ([video](https://www.youtube.com/watch?v=tH1giUC3Hx8)).
- **Timed interval during a waypoint flight: not programmable.** You start it by hand:
  - wesbarris (Litchi forum) [A]: *"DJI's implementation does not support time or distance intervals in waypoint missions"* ([Litchi forum](https://forum.flylitchi.com/t/dji-mini-5-pro-photo-interval-setup/28726), Sep–Oct 2026).
  - DroneTM: WPML interval triggers are *"DJI enterprise models only. DJI fly implements a subset"* (#612, 1 Jun 2026).
  - Skyplanr: *"DJI Fly doesn't reliably honour interval triggers"* ([limits guide](https://skyplanr.com/guides/dji-fly-waypoint-limits), last checked 2026-10-20).
  - The minimum, once started by hand, is the normal Timed Shot minimum (2 s at 12 MP).
- **Other limits:**
  - 200 waypoints per mission; no automatic resume after a battery swap. See **§1.8 Limits** for sources and how to split.
  - The manual says *"The flight route will curve between waypoints, so the aircraft altitude between waypoints may become lower than the altitudes of the waypoints"*.
  - DroneTM notes controllers struggle above ~120 waypoints.

<a id="p1-7"></a>

### 1.5 Hover-and-shoot time per waypoint (12 MP)

- No published Mini 4 Pro or Mini 5 Pro 12 MP waypoint timing report was found. I searched again on 1 Nov 2026. **Skyplanr:** *"A stop costs a few seconds per photo."*
- **Old figure, now labelled 50 MP: 6 s per stop.** The earlier draft used this value, and Lucas notes it reflects 50 MP capture, where the camera needs ~5 s between photos (the DJI 50 MP Timed Shot minimum is 5 s). It came from Skyplanr's Air 3S benchmark: 171 photos in *"about 27 minutes in the air"*, which gives (27 − 7.7 − 3) × 60 / 171 ≈ 5.7 s per stop [D]. Caveat: Skyplanr does not state the photo mode for that benchmark. Keep 6 s only as the **50 MP / conservative** case (`--stop-s 6`).
- **12 MP model (new default in the calculator) [ASSUMPTION/D].** One photo leg of spacing S at cruise v, with acceleration a and a hold h at the waypoint, takes:
  - **t = S/v + v/a + h** (trapezoid), or t = 2√(S/a) + h if the leg is too short to reach v.
  - *a* = 2 m/s² [ASSUMPTION; not published for the Mini 5 Pro].
  - *h* = 1.5 s, made up of a 1 s waypoint hover plus ~0.5 s settle [ASSUMPTION].
  - The 12 MP camera cycle (2 s, the Timed Shot minimum, DJI spec) never binds, because each leg is already ≥5 s.
  - Overhead beyond pure cruise is v/a + h ≈ **4 s per photo** (2.5 + 1.5). The old flat model gave 6 s.
  - Result for the 60 m grid (S = 13.1 m, v = 5 m/s): **6.6 s per photo including transit**, against 8.6 s in the old 50 MP model.
  - Sensitivity: *a* = 3, *h* = 1 gives 5.3 s per photo; *a* = 1.5, *h* = 2.5 gives 8.4 s per photo.
- **Check it on the first flight:** divide the logged waypoint-segment time by the photo count, then rerun with `--accel`/`--hold` (or `--stop-s`).

<a id="p1-8"></a>

### 1.6 microSD speed class

- DJI's recommended list is all **A2 V30** cards: Lexar Silver Plus (64 GB–1 TB) and Kingston Canvas Go! Plus (64–512 GB) ([DJI spec](https://www.dji.com/mini-5-pro/specs)).
- V30 means 30 MB/s sustained write. **Measured Mini 5 Pro 12 MP JPEG: median 10.9 MB (range 6.6–20.1 MB, n = 951)** from the Matt1Up Hugging Face dataset (Aug 2026, EXIF FC9313, 8.7 mm). MavicMapper's planning values are ~7 MB JPEG and ~25 MB RAW; the DNG size was not measured. JPEG+RAW (~36 MB) every 2 s needs ≈ 18 MB/s, so **V30 has ~2× headroom [D]**. A slower U1/V10 card (10 MB/s) would bottleneck JPEG+RAW at 2 s [D].
- Card volume [D]: the 669-photo example is ≈ 7.3 GB JPEG or ≈ 24 GB JPEG+DNG. A 128 GB card is enough. The 42 GB internal storage is a backup.

<a id="p1-9"></a>

### 1.7 Flight time per battery

| Source | Standard (2788 mAh, 19.52 Wh) | Plus (4680 mAh, 33.51 Wh) |
|---|---|---|
| DJI max (windless lab, 21.6/25.2 km/h cruise) | 36 min | 52 min |
| DJI "typical" (breeze, 4K/60 recording profile) | 21 min | 33 min |
| GadgetGuy, MavicPilots [A], *"safe, realistic"* | *"20 to 25 minutes"* | *"35 to 45 minutes"* |
| FrankWanders, r/mini5pro [A] | *"between 15 minutes to 30 minutes … (typically in between 20-25)"* | — |
| DroneXL hover test (Quito, ~2,850 m) | 29 min until forced landing | — |
| Raptorman, MavicPilots [A] | — | *"nearly 32 minutes with around 25% remaining"* |
| Skyplanr planning rule | "within 70 % of the rated battery time" → 25 min [D] | → 36 min [D] |

- **Plan:**
  - **Standard battery: 20 min usable, ~17 min of capture** (≈ DJI typical, and ≈ 55 % of rated, which is more conservative than Skyplanr's 70 %, allowing for Kaslo's cold, mountain-valley wind and the Brake obstacle action).
  - **Plus battery: 33 min usable, ~30 min of capture.**
- ⚠ **Weight:**
  - The DJI spec gives a take-off weight of *"249.9 g … ± 4 g"* with the standard battery. The Plus battery weighs ~117 g against ~71.2 g for the standard, which puts the drone clearly over 250 g. Raptorman [A] weighed his with the Plus at 299 g.
  - In Canada, a drone over 250 g brings registration and pilot-certificate requirements. **I did not check this against Transport Canada this turn; confirm it before using the Plus battery.**
- Sources: [DJI spec](https://www.dji.com/mini-5-pro/specs); [MavicPilots "Longest Flight Time"](https://mavicpilots.com/threads/longest-flight-time.156434/) (20 May 2026); [r/mini5pro](https://www.reddit.com/r/mini5pro/comments/1sxlcf3/standard_battery_life/) (28 Apr 2026, search snippet only); [DroneXL](https://dronexl.co/2025/10/22/dji-mini-5-pro-battery-life-test-long-last/) (22 Oct 2025).

---

<a id="p1-10"></a>

### 1.8 Limits: waypoints, photos, storage, resume

Every row was re-checked against a page retrieved on 1 Nov 2026 (MT). Anything not backed by a retrieved page is marked **unverified**.

| Limit | Value | Source / status |
|---|---|---|
| Waypoints per DJI Fly mission | **200.** Skyplanr: *"DJI Fly refuses a mission with more than 200 waypoints, whatever the drone"*, and *"a DJI RC 2 or a low-end phone gets sluggish from about 120 waypoints"*. **Disputed for imported KMZ [A]:** wesbarris says *"There is no hard limit of the number of waypoints in a DJI Fly mission… the largest I have heard of successfully working is around 800 waypoints"*. Another user reports DJI said *"the 200 waypoint limitation is only a guideline. It depends how heavily the waypoints are weighted"*; that user's RC 2 froze *"around waypoint 156\186"*. **Plan to 200.** | **Verified:** [Skyplanr limits](https://skyplanr.com/guides/dji-fly-waypoint-limits) (checked 2026-10-20); [Litchi forum #25646](https://forum.flylitchi.com/t/merging-waypoint-missions-into-a-single-mapping-view/25646) (17–24 Jul 2025) [A]; [DroneTM DJI Fly docs](https://docs.drone.hotosm.org/manuals/dji/dji-fly/) (*"mostly a problem when the number of waypoints exceeds ~120"*) |
| Actions per waypoint | **One Camera Action** (*"Choose between None, Take Photo, and Start or Stop Recording"*). Hovering Time, heading and gimbal tilt are set per waypoint. | **Verified:** [Mini 4 Pro user manual p. 43](https://www.manualsdir.com/manuals/853498/dji-mini-4-pro-drone-fly-more-combo-plus-with-rc-2-controller.html?page=43). Same DJI Fly UI as the Mini 5 Pro is assumed, not checked. |
| Photos per mission | No cap found in any source. In practice: *"For a mapping grid, the cap means about 200 photos per flight, because each photo is a waypoint with a stop."* | Practical figure **verified:** [Skyplanr waypoints guide](https://skyplanr.com/guides/dji-waypoints). "No cap" is **unverified** (no source says so). |
| Timed Shot count | No count cap found in any source. The 2 s minimum at 12 MP is confirmed (andrewharvey, DroneTM #612, 22 Apr 2026: *"in 12MP mode you can go down to 2s intervals"*). Matt1Up's 951-frame Mini 5 Pro set has 894 of 950 gaps at exactly 3 s, with the longest unbroken 3 s run 65 frames [D, from filename timestamps]. | 2 s and the cadence are **verified:** [DroneTM #612](https://github.com/hotosm/drone-tm/issues/612); [Matt1Up dataset](https://huggingface.co/datasets/Matt1up/drone-building-scans). "No count cap" is **unverified**. |
| Interval trigger inside a KMZ | **Not honoured.** spwoodcock (DroneTM, 1 Jun 2026): *"seems its DJI enterprise models only. DJI fly implements a subset of the full spec"*. Skyplanr: DJI Fly *"doesn't reliably honour interval triggers"*. | **Verified:** [DroneTM #612](https://github.com/hotosm/drone-tm/issues/612); [Skyplanr limits](https://skyplanr.com/guides/dji-fly-waypoint-limits) |
| KMZ import (third-party planners) | **No import button**: *"make a placeholder mission, then replace its file under the same name"*. DroneTM's *"'waylines' mode… removes all points between which the altitude does not vary significantly (>5m)"*, and you then run Timed Shot at 2 s yourself. The WaypointMap Mini 5 Pro page lists "Import KMZ Missions" and "KMZ Installer" but **says nothing about splitting**, so the earlier "split-mission feature" claim is **unverified** and withdrawn. The DJI support quote "DJI Fly does not support KML flight route import" appeared only in a search snippet; the DJI help page did not load. **Unverified.** | **Verified:** [Skyplanr waypoints guide](https://skyplanr.com/guides/dji-waypoints); [DroneTM DJI Fly docs](https://docs.drone.hotosm.org/manuals/dji/dji-fly/); [WaypointMap Mini 5 Pro](https://www.waypointmap.com/drone/dji-mini-5-pro-automated-mission-flight-planning) (read; no split) |
| Max mission distance | Max Distance *"restricts the flight radius around the Home Point"* (user-set). With weak GNSS, *"Altitude is restricted to 30 m from the takeoff point"* (when lighting is sufficient). **A separate mission-length cap: none found, unverified.** | **Verified:** [Mini 5 Pro user manual v1.0 (2025.09)](https://dl.djicdn.com/downloads/DJI_Mini_5_Pro/UM/DJI_Mini_5_Pro_User_Manual_en.pdf) p. 18–19. DJI's download page lists a 2025-12-10 revision, which I did not read. |
| Storage | Measured 12 MP JPEG: **median 10.88 MB, range 6.57–20.11 MB, n = 951**. From that [D]: a 128 GB card holds ~11,700 JPEG; 42 GB internal holds ~3,800 JPEG. **JPEG+DNG figures (~3,200 / ~1,150) use a 25 MB DNG planning value that is unverified** (not measured or re-retrieved this turn). | JPEG **verified:** [Matt1Up dataset](https://huggingface.co/datasets/Matt1up/drone-building-scans) (Aug 2026, file sizes via the HF API). 42 GB internal is from the DJI spec, cited in §0. |
| File numbering | In the Matt1Up set, `DJI_20260822183427_0999_D.JPG` is followed by `DJI_20260822183433_0002_D.JPG`: the counter wraps after 0999, and timestamps keep names unique. Whether the Mini 5 Pro stays in the same folder is **unverified** (the dataset is flattened). Older DJI models make a new folder: greyarro.ws (Mavic Pro) *"created a new folder and incremented that by 1"* [A]. MavicPilots: *"There is no Continuous file index mode setting in the Fly app"* [A]. | **Verified:** [Matt1Up dataset](https://huggingface.co/datasets/Matt1up/drone-building-scans) (filenames); [greyarro.ws](https://greyarro.ws/t/dji-filenames-rolling-over-the-1-000-mark-or-not/7415) [A]; [MavicPilots "File Numbering"](https://mavicpilots.com/threads/file-numbering.94647/) [A] |
| Resume after battery swap | **No automatic resume.** Pix-Pro (Mini 4 Pro, 6 Jun 2024): *"Once you land with a paused waypoint flight, it will reset, so you must remember the last point"*. Skyplanr: *"DJI Fly doesn't pick the mission up again. Split the job instead: two batteries means two missions"*. Manual resume: *"Users can change the Start Point if necessary"* (Mini 4 Pro manual). Dronelink expert (18 Oct 2025) [A]: choose *"the one that it recently passed instead of the next one otherwise you will have a gap"*. | **Verified:** [Pix-Pro multi-battery](https://www.pix-pro.com/blog/multi-battery-waypoints); [Skyplanr limits](https://skyplanr.com/guides/dji-fly-waypoint-limits); [Mini 4 Pro manual p. 44](https://www.manualsdir.com/manuals/853498/dji-mini-4-pro-drone-fly-more-combo-plus-with-rc-2-controller.html?page=44); [Dronelink community](https://support.dronelink.com/hc/en-us/community/posts/45725257725843-Waypoint-with-KMZ-battery-replacement) [A] |

**Planning rule [D]:** each flight gets ≤200 waypoints **and** ≤17 min of capture on a standard pack (≤30 min on a Plus). At the 12 MP stop time, **battery time binds before the 200 cap** on a standard pack: ~150 stops fill 17 min. On a Plus, the 200 cap binds instead (200 × 6.6 s ≈ 22 min). Split at line ends. Consecutive segments can share one KMZ, because heading and gimbal tilt are set per waypoint (Mini 4 Pro manual p. 43).

<a id="p1-11"></a>

## 2. Calculations

<a id="p1-12"></a>

### 2.1 Geometry and moving-capture limits (12 MP, 2 s)

**Inputs (DJI spec):**
- Diagonal FOV 84°; 24 mm equivalent; 4096×3072 px (4:3).
- DJI does not publish the physical sensor dimensions or the true focal length, so everything below is computed from the FOV, which gives the same result.

**Formulas [D]:**
- Footprint diagonal D = 2H·tan(42°) = 1.8008·H
- Width (long side, across-track) W = D·4/5 = 1.4407·H. Height (short side, along-track with the nose forward) L = D·3/5 = 1.0805·H
- GSD = W / 4096 = 0.03517·H cm/px (H in m). At 60 m this gives 2.11 cm, which matches Skyplanr's 2.1 cm.
- Photo spacing S = L·(1 − front). Line spacing B = W·(1 − side). Speed cap at interval t: v_max = S / t
- Rolling-shutter skew (px) = v·t_r / GSD. Motion blur (px) = v·t_shutter / GSD
- **[ASSUMPTION] readout t_r = 20 ms.** The Mini 5 Pro value is not published. The Mini 4 Pro 12 MP proxy is 16–21 ms, and ODM's unknown-camera default is 30 ms. Earlier survey method.

| AGL (m) | GSD (cm/px) | Footprint W×L (m) | Overlap | Spacing S (m) | Line B (m) | v_max @2 s (m/s) | Skew @v_max (px) | Blur @1/1000 (px) | v for ≤1 px skew (m/s) | Stop-per-photo? |
|---|---|---|---|---|---|---|---|---|---|---|
| 30 | 1.06 | 43.2×32.4 | 80/70 | 6.5 | 13.0 | 3.24 | 6.1 | 0.31 | 0.53 | **Yes** |
| 30 | 1.06 | | 85/80 | 4.9 | 8.6 | 2.43 | 4.6 | 0.23 | 0.53 | **Yes** |
| 40 | 1.41 | 57.6×43.2 | 80/70 | 8.6 | 17.3 | 4.32 | 6.1 | 0.31 | 0.70 | **Yes** |
| 40 | 1.41 | | 85/80 | 6.5 | 11.5 | 3.24 | 4.6 | 0.23 | 0.70 | **Yes** |
| 60 | 2.11 | 86.4×64.8 | 80/70 | 13.0 | 25.9 | **6.48** | 6.1 | 0.31 | 1.06 | **Yes** |
| 60 | 2.11 | | 85/80 | 9.7 | 17.3 | **4.86** | 4.6 | 0.23 | 1.06 | **Yes** |
| 80 | 2.81 | 115.3×86.4 | 80/70 | 17.3 | 34.6 | 8.64 | 6.1 | 0.31 | 1.41 | **Yes** |
| 80 | 2.81 | | 85/80 | 13.0 | 23.1 | 6.48 | 4.6 | 0.23 | 1.41 | **Yes** |
| 100 | 3.52 | 144.1×108.0 | 80/70 | 21.6 | 43.2 | 10.8 | 6.1 | 0.31 | 1.76 | **Yes** |
| 100 | 3.52 | | 85/80 | 16.2 | 28.8 | 8.10 | 4.6 | 0.23 | 1.76 | **Yes** |
| 120 | 4.22 | 172.9×129.7 | 80/70 | 25.9 | 51.9 | 12.97* | 6.1 | 0.31 | 2.11 | **Yes** |
| 120 | 4.22 | | 85/80 | 19.4 | 34.6 | 9.72 | 4.6 | 0.23 | 2.11 | **Yes** |

\* This is above MavicMapper's 12 m/s waypoint-leg cap. 120 m AGL is also the Canadian ceiling, so leave margin for terrain.

<a id="p1-13"></a>

### 2.2 Key result: skew does not depend on altitude [D]

At the speed cap, skew = (1 − front)·3072 px·t_r / t.
- 80 % front: 614 px × 0.020/2 = **6.1 px**.
- 85 % front: **4.6 px**.

Flying higher does not help, because GSD and the speed cap scale together. To keep skew ≤1 px you would have to fly at ≤GSD/t_r (1.06 m/s at 60 m). With a 2 s interval that means photos ~2 m apart, roughly 97 % overlap, and about 6× the photo count. **So: stop-per-photo for anything you want sharp. Moving Timed Shot only works as a fallback with RS compensation in processing.** If the true readout is shorter, skew scales down linearly (10 ms gives 3.1 px at 80 % front), so it still exceeds 1 px. Motion blur at 1/1000 s is not the problem: it stays ≤0.31 px.

<a id="p1-14"></a>

### 2.3 Orbits

**Formulas [D]:**
- Circumference C = 2πR
- Moving speed for N photos at interval t: v = C/(N·t). Ring time = N·t.
- Skew ≈ v·t_r / (slant · IFOV), with IFOV ≈ 3.05×10⁻⁴ rad/px and slant = √(R² + H²)
- Stop-and-shoot ring (12 MP) ≈ N × (arc/3 + 3/a + 1.5 s), with arc = C/N, 3 m/s between stops, and a = 2 m/s² [ASSUMPTION, §1.5]. The old 50 MP figure was N × 6 s + C/3.

| Ring | N | Moving: time @2 s | Moving: speed | Moving: skew | Stop-and-shoot: 12 MP (old 50 MP) |
|---|---|---|---|---|---|
| R 40 m @ 25 m AGL | 36 | 72 s | 3.5 m/s | ~4.9 px | ~3.2 min (5.0) |
| R 60 m @ 40 m AGL | 36 | 72 s | 5.2 m/s | ~4.8 px | ~3.9 min (5.7) |
| R 90 m @ 60 m AGL | 36 | 72 s | 7.9 m/s | ~4.8 px | ~4.9 min (6.7) |
| R 90 m @ 60 m, N = 48 | 48 | 96 s | 5.9 m/s | ~3.6 px | ~5.5 min (7.9) |

**How to fly the rings:**
- **POI + Timed Shot** (Pix-Pro, from the survey): has no numeric speed setting, so you can't hold an exact N.
- **Hyperlapse Circle:** has a speed setting.
- **Waypoint ring:** 36 waypoints facing the POI, with Take Photo and 1–2 s hover at each. This is stop-and-shoot, sharp, and costs 36 of the 200 waypoints. All three rings (108 waypoints, ~12 min) fit in one flight.

**Time per stop-and-shoot photo:** the 12 MP leg model (§1.5). The 6 s figure is the 50 MP / conservative case.

<a id="p1-15"></a>

### 2.4 Worked example: ~200 × 200 m Kaslo block

**Plan:**
- Nadir grid at 60 m, 80/70, with one extra line each side.
- Two crossed oblique grids (N–S and E–W, gimbal −45° to −60°) at the same 60 m and the same spacing. This is conservative: the oblique footprint is larger, so real overlap is higher.
- Three orbit rings as in §2.3.

Output of `python3 docs/research/tools/mini5pro_capture_calc.py --agl 60 --site 200 200 --orbit-radius 40 60 90 --orbit-agl 25 40 60` **[D]**:

| Block | Photos | Moving, timed 2 s (6.5 m/s, +8 s per turn) | Stop-per-photo, **12 MP** (6.6 s/photo) | Stop-per-photo, old **50 MP** 6 s/stop (8.6 s/photo) |
|---|---|---|---|---|
| Nadir grid (11 lines × 17) | 187 | 7.8 min | 22.0 min | 26.9 min |
| Oblique grid 1 | 187 | 7.8 min | 22.0 min | 26.9 min |
| Oblique grid 2 | 187 | 7.8 min | 22.0 min | 26.9 min |
| 3 orbit rings (36 each) | 108 | 3.6 min | 12.0 min | 17.4 min |
| **Total** | **669** | **~27 min → 2 standard batteries** | **~78 min → 5 standard batteries** (4 with the Plus) | ~102 min → 7 standard batteries |

**Mission split [D]:**
- Each 187-waypoint grid fits under the 200-waypoint cap. Stop-per-photo, though, a grid takes 22 min, which is more than a standard pack's 17 min, so **each grid must still be split**.
- Calculator stream-fill for the stop-per-photo option (≤17 min, ≤200 wp per flight), with splits moved to line ends in practice:

| Flight | Capture | Waypoints | Content |
|---|---|---|---|
| 1 | 17.0 min | 144 | Nadir 1–144 |
| 2 | 17.0 min | 144 | Nadir 145–187 + Oblique 1 1–101 |
| 3 | 17.0 min | 144 | Oblique 1 102–187 + Oblique 2 1–58 |
| 4 | 17.0 min | 149 | Oblique 2 59–187 + Ring R40 (20) |
| 5 | 10.3 min | 88 | R40 (16) + R60 + R90 |

- If you would rather keep the KMZs simple (one grid half per flight, ~94 wp each, rings together), that is **7 flights**.
- **Plus battery** (≤30 min capture): the 200-waypoint cap binds instead, giving 4 flights of 200 / 200 / 200 / 69 waypoints.
- **Moving option:** timed grids use ~2 waypoints per line, so the cap never binds. 2 flights.

**Sensitivity [D]** (stop-per-photo / hybrid, standard packs):
- a = 3 m/s², hold 1 s: 64 / 56 min → 4 / 4 batteries.
- a = 1.5 m/s², hold 2.5 s: 97 / 80 min → 6 / 5 batteries.
- **85/80 overlap:** 15 lines × 22 = **330 waypoints per grid, which exceeds the 200 cap (≥2 KMZ per grid)**. 1,098 photos; stop-per-photo 116 min → 7 batteries; hybrid 94 min → 6. The earlier "242 per grid" figure was wrong: 242 is the 85/70 nadir count.
- Storage: 669 photos ≈ 7.3 GB JPEG or ≈ 24 GB JPEG+DNG.

**Recommended hybrid for Kaslo:**
- Fly the **obliques and orbits stop-per-photo**. They carry most of the 3DGS appearance and view information.
- Fly the **nadir grid moving at ~4.9 m/s with 85 % front** (≈10 min, 242 JPEGs), then enable RS correction for that block in processing. The nadir is mostly used to tie into the 1 m BC LiDAR.
- Estimate [D]: 9.9 + 2 × 22.0 + 12.0 ≈ **66 min of capture → 4 standard batteries**, stream-filled: (1) nadir + Oblique 1 wp 1–60; (2) Oblique 1 61–187 + Oblique 2 1–17; (3) Oblique 2 18–161; (4) Oblique 2 162–187 + 3 rings. Each flight is ≤144 waypoints.
- With the old 50 MP 6 s figure this was ~84 min, or 5 batteries.
- **Bring 6 batteries** as margin for the stop-time assumption, line-end splits and wind, plus a charging hub (3 standard batteries charge in ~115 min, per the DJI spec).

---

<a id="p1-16"></a>

## 3. Sources (retrieved 1 Nov 2026 unless dated)

- Skyplanr, "DJI Fly waypoint limits" (last checked 2026-10-20): https://skyplanr.com/guides/dji-fly-waypoint-limits
- Skyplanr, "DJI waypoints" guide (last checked 2026-10-20): https://skyplanr.com/guides/dji-waypoints
- Litchi forum, "Merging waypoint missions into a single mapping view" (Jul 2025) [A]: https://forum.flylitchi.com/t/merging-waypoint-missions-into-a-single-mapping-view/25646
- HOT DroneTM, "Flying with DJI Fly" docs (~120 waypoints, waylines mode, 500 m Max Altitude): https://docs.drone.hotosm.org/manuals/dji/dji-fly/
- Pix-Pro, "Multi-battery Scans with Pixpro Waypoints" (Lukas Zmejevskis, 6 Jun 2024): https://www.pix-pro.com/blog/multi-battery-waypoints
- Dronelink community, "Waypoint with KMZ - battery replacement" (18 Oct 2025) [A]: https://support.dronelink.com/hc/en-us/community/posts/45725257725843-Waypoint-with-KMZ-battery-replacement
- DJI Mini 4 Pro user manual (© 2023), pp. 43–44 (camera action, hovering time, Start Point): https://www.manualsdir.com/manuals/853498/dji-mini-4-pro-drone-fly-more-combo-plus-with-rc-2-controller.html?page=43 and ?page=44
- DJI Mini 5 Pro user manual v1.0 2025.09 (Max Distance, weak-GNSS 30 m): https://dl.djicdn.com/downloads/DJI_Mini_5_Pro/UM/DJI_Mini_5_Pro_User_Manual_en.pdf
- Matt1up, "drone-building-scans" Hugging Face dataset (Aug 2026; 951 flat-roof 12 MP JPEGs; sizes and filenames read via the HF API): https://huggingface.co/datasets/Matt1up/drone-building-scans
- DroneTM issue #612 (2 s at 12 MP, 22 Apr 2026; interval triggers enterprise-only, 1 Jun 2026): https://github.com/hotosm/drone-tm/issues/612
- DroneTM issue #777 (ivangayton, 13 May 2026: Mini 5 Pro processed as 12 MP JPEG): https://github.com/hotosm/drone-tm/issues/777
- greyarro.ws, "DJI filenames - Rolling over the 1,000 mark (or not)" [A]: https://greyarro.ws/t/dji-filenames-rolling-over-the-1-000-mark-or-not/7415
- MavicPilots, "File Numbering" [A] (no Continuous file index in DJI Fly): https://mavicpilots.com/threads/file-numbering.94647/
- WaypointMap, Mini 5 Pro page (read: lists KMZ import/installer, no splitting stated): https://www.waypointmap.com/drone/dji-mini-5-pro-automated-mission-flight-planning
- **Unverified:** DJI support "DJI Fly does not support KML flight route import" (search snippet only; the DJI help page did not load).
- **Unverified:** r/dji, "Mini 4 pro waypoint mission questions" (28 Oct 2023) [A] (search snippet only; Reddit returned 403): https://www.reddit.com/r/dji/comments/17hkbrz/mini_4_pro_waypoint_mission_questions/
- DJI, Mini 5 Pro specs (timed and burst intervals, shutter, ISO, FOV, image size, flight times, battery, recommended microSD): https://www.dji.com/mini-5-pro/specs and https://www.dji.com/fi/support/product/mini-5-pro
- DJI, Mini 5 Pro User Manual v1.0 (2025.09): Waypoint Flight §4.5, SmartPhoto notes: https://prod-pim.s3.pl-waw.scw.cloud/product-manuals/DJI_Mini_5_Pro_User_Manual_EN.pdf
- Uplink Imaging, Mini 5 Pro waypoints (Oct 2026): https://www.uplinkimaging.com/pages/mini-5-pro-waypoints ; photo modes: https://www.uplinkimaging.com/pages/mini-5-pro-record-video
- DroneTM, "Flying with DJI Fly" (12 MP JPEG for 2 s; manual interval start): https://docs.drone.hotosm.org/manuals/dji/dji-fly/
- hotosm/drone-tm issue #612 (5 s vs 2 s; WPML interval triggers enterprise-only), Apr–Jun 2026: https://github.com/hotosm/drone-tm/issues/612
- MavicMapper, Mini 5 Pro planner page (2 s / 2 s planning values, file sizes, 12 m/s leg cap): https://www.mavicmapper.jk4u.net/drones/dji-mini-5-pro/
- Litchi forum, "Dji mini 5 pro photo interval setup" (Sep–Oct 2026): https://forum.flylitchi.com/t/dji-mini-5-pro-photo-interval-setup/28726
- Skyplanr, DJI Fly mapping guide (stop-per-photo, 200 waypoints, 70 % battery rule, 27 min benchmark): https://skyplanr.com/guides/dji-fly-mapping
- MavicPilots, "Shortest Photo interval available?" (Mavic 2 Pro RAW precedent): https://mavicpilots.com/threads/shortest-photo-interval-available.93192/
- MavicPilots, "Longest Flight Time" (20 May 2026): https://mavicpilots.com/threads/longest-flight-time.156434/
- r/mini5pro, "Standard Battery Life" (28 Apr 2026, search snippet only): https://www.reddit.com/r/mini5pro/comments/1sxlcf3/standard_battery_life/
- DroneXL, Mini 5 Pro battery test (22 Oct 2025): https://dronexl.co/2025/10/22/dji-mini-5-pro-battery-life-test-long-last/
- VicVideoPic, Mini 5 Pro time-lapse and hyperlapse tutorial: https://vicvideopic.com/dji-mini-5-pro-time-lapse-and-hyperlapse-tutorial/
- Rolling-shutter readout proxy and ODM default: see [Part 2](#part-2) [§2](#p2-3) and [sources](#p2-8).

---

<a id="part-2"></a>

# Part 2. Drone → 3D Gaussian Splatting: preferred capture settings — forum & vendor survey
**Prepared for:** Lucas Crawford (DJI Mini 5 Pro, Kaslo BC, paired with 1 m BC LiDAR)
**Compiled:** Sun 1 Nov 2026, ~14:00–15:40 MT (America/Edmonton) by Grok Bot; **revised ~16:00 MT** to merge signed-in Reddit comment notes (15 threads).
**Companion to:** [`2026-10-31-lidar-aviation-digest.md`](2026-10-31-lidar-aviation-digest.md) (its capture checklist flagged "75–85 % overlap" and "ISO 100–400" as unsourced; both are tested below).

<a id="p2-1"></a>

## How to read this
- Every claim links to a page that was actually retrieved this session. The date is the post or page date where one was shown; "n.d." means no date was visible.
- **[A]** = anecdote (a single forum or Reddit user's experience). **[V]** = vendor or product guide. Most vendor guides sell processing or a planner, so treat them as informed but self-interested. **[D]** = my own arithmetic from the cited numbers.
- **Independence:** Teleport's guide and Splatimation's guide use near-identical structure, numbers and phrasing (frame-share orbits, 80/70, 1/500–1/1000, ISO 100–400, "no ND"). They are counted as **one** source below. In the Reddit thread, a Skyplanr planner (Teleport's competitor) paraphrases the Teleport recipe, and that is not counted again.
- **Coverage limits:**
  - **Reddit:** comments on 15 threads (r/GaussianSplatting, r/UAVmapping, r/dji, r/photogrammetry) were read in a signed-in, read-only session and summarised in `work/reddit-signed-in-notes.md`. Quotes below are copied verbatim from those notes. Per-comment upvotes were not visible, so no vote weighting was possible, and Reddit dates in those notes are relative ("~1 mth ago" as of 1 Nov 2026). Several more search hits were listed but not opened (see the notes file).
  - The one Mini 5 Pro-specific splat test thread (r/GaussianSplatting 1o04xk3) has had its post removed by Reddit's filters. Its remaining comments contain no settings ("Nothing actionable").
  - Polycam's help centre and a GLOMAP GitHub issue were behind a bot wall or timed out on re-check. Polycam numbers come from an earlier fetch this session.
  - I found **no measured rolling-shutter readout time for the Mini 5 Pro** anywhere.

---

<a id="p2-2"></a>

## 1. Consensus settings table

"# agree" counts independent sources that state a value inside the recommended range. Confidence is about whether practitioners agree, not whether the value is optimal for Kaslo.

| Setting | Recommended value / range | # agree (independent) | Key links | Confidence |
|---|---|---|---|---|
| **Front / side overlap (grids)** | **80 % / 70 %** is the modal value; 85/80 "when quality matters"; floor ~75/65 for 3D | ~10 within 70–85 %: Splatimation≡Teleport, One3D, THE FUTURE 3D, Kewo, Skyplanr, Geofront, MapTiler (75–80), PIX4D/Polycam (70–80 front), Reflct (70–80), Altamira (85/80 vineyards) | [Splatimation](https://splatimation.com/drone-capture.html), [Kewo](https://kewocorp.com/tools/aerial3d-waypoints/), [Skyplanr](https://skyplanr.com/guides/dji-fly-mapping), [MapTiler](https://docs.maptiler.com/guides/geosplats/drone-capture/), [FUTURE3D](https://www.thefuture3d.com/blog/gaussian-splatting-drone-data-dji-m4e-workflow/), [Altamira](https://altamiradrones.com/guides/planning-flights-dji-mini-5-pro/), [Reflct](https://docs.reflct.app/capturing_gaussian_splats) | **High.** The digest's 75–85 % is now sourced. Outliers are in §2. |
| **Views per surface** | Every surface seen from ≥3–4 positions (not just directions) | 3: MapTiler ("at least 3 to 4"), Splatimation ("3+ viewpoints"), AutoWaypoints (≥3 frames) | MapTiler, Splatimation, [AutoWaypoints](https://autowaypoints.com/drones/dji-mini-5-pro-photogrammetry-gaussian-splatting) | High |
| **Obliques, not nadir-only** | Nadir-only gives "melted walls". Grid tilt −45° to −60° (−70° for photogrammetry-style grids). Orbits −30/−45° high, −10/−20° low | 7: DroneDeploy (30–45°, "avoid 100% nadir"), MapTiler, Splatimation, Kewo (−60° cross-grid), Skyplanr (−60 to −75), FUTURE3D (5-direction), 3DGS Viewers | [DroneDeploy](https://help.dronedeploy.com/hc/en-us/articles/36102714208023-Gaussian-Splats) (upd. 26 Aug 2026), MapTiler, Splatimation, Kewo, [Skyplanr Reddit post](https://www.reddit.com/r/GaussianSplatting/comments/1xjs0nf/i_built_a_waypoint_planner_for_dji_drones_do_its/) (30 Oct 2026), [3DGS Viewers](https://www.3dgsviewers.com/learn/guide/drone) | **High** that obliques are needed; exact angle varies (§2) |
| **Multi-altitude / crosshatch + many orbits** | Two crossed grids at two heights (e.g. ~70 m then ~45 m), plus orbits at several heights per structure. Practitioners report **4–6 orbits, including 1–2 from far away** to cut floaters. | 7: Splatimation≡Teleport (incl. MeowNet [A, Teleport]), MapTiler, Kewo (50 m nadir + 40 m oblique + 2 orbit rings), 3DGS Viewers, CptCaramack [A] (*"I usually do 4-6 orbits"*; *"do an orbit or two from pretty far away to get rid of atmospheric artifacts and floating stuff close to the subject"*), Sonnyc56 [A] (*"shoot several small looped videos at different heights"*), BrainIesss [A] (*"capture video and manually perform loops"*) | Splatimation, MapTiler, Kewo, [r/GS 1mmhtjt](https://www.reddit.com/r/GaussianSplatting/comments/1mmhtjt/tips_for_doing_dron_gaussian_splatting/) (~1 yr old), [r/GS 1mtj5wj](https://www.reddit.com/r/GaussianSplatting/comments/1mtj5wj/full_tree_attempt_shot_with_dji_air_2s/), [r/dji 1kgdj29](https://www.reddit.com/r/dji/comments/1kgdj29/used_my_air_3_to_3d_capture_an_entire/) | High |
| **Orbit density** | ≥36 photos per ring; ~100 on high orbits rising to ~250 on the closest | 3: Pix-Pro (≥36), Kewo (36 per ring), Splatimation (100–250) | [Pix-Pro POI](https://www.pix-pro.com/blog/dji-mini-5-pro-poi-photogrammetry) (30 Jul 2026), Kewo, Splatimation | Medium (36 is a floor; the numbers differ by ×3–7) |
| **Teleport loop geometry** (single building) | Three loops, each higher and wider: building shrinks from ~50–75 % of frame to ~10–40 %; tilt steps from 10–20° to 30–45°; high loop ~3–5× building size; vertical "cascades" up to the first loop's height; a photo every 2–3 s; 45° forward-down crosshatch for large sites. MeowNet [A]: *"the top ~1/4 of the frame as the horizon/sky"*, so cameras form *"a sphere of camera angles all pointing inwards"*. | 1 vendor family (Teleport≡Splatimation); the numbers come from the Skyplanr developer's **paraphrase** of the Teleport guide in [r/GS 1xjs0nf](https://www.reddit.com/r/GaussianSplatting/comments/1xjs0nf/i_built_a_waypoint_planner_for_dji_drones_do_its/), not a direct quote, so check against the guide itself | [Teleport](https://get.teleport.varjo.com/product-pages/drone-capture-guide), [Splatimation](https://splatimation.com/drone-capture.html), [r/dji 1kgdj29](https://www.reddit.com/r/dji/comments/1kgdj29/used_my_air_3_to_3d_capture_an_entire/) | Medium. Vendor-backed with "tens of thousands of captures", but Kind-Principle1505 [A] noted there is no published PSNR/SSIM validation ([r/GS 1vbpx1i](https://www.reddit.com/r/GaussianSplatting/comments/1vbpx1i/made_a_drone_capture_guide_for_3dgs/)). |
| **Shutter speed** | **≥1/500 s; 1/1000 s or faster while moving** (1/2000 in bright sun) | 9: Splatimation≡Teleport, MapTiler (1/500–1/1000), One3D, FUTURE3D, Kewo (1/1000+), GIJA (1/1000–1/4000), Polycam, CVxTz [A] (*"force the shutter speed to 1/1000 to reduce motion blur"*), mtcwby [A, r/UAVmapping] (*"set it for 1/1000 assuming this is a daytime flight"*) | Splatimation, MapTiler, Kewo, [GIJA](https://gijamaps.com/guide/mapping-mission-mini-5-pro), [r/GS 1uugct0](https://www.reddit.com/r/GaussianSplatting/comments/1uugct0/open_source_gaussian_splatting_recipe_with_a/) (12 Jul 2026), [r/UAVmapping 172dx2q](https://www.reddit.com/r/UAVmapping/comments/172dx2q/what_software_to_use_for_drone_mapping_and/) | **High.** Lower values only apply when hovering (§2). |
| **ISO** | **Fixed and low: 100, up to ~400.** Raise ISO before slowing the shutter. | 5: One3D (100, max 400), Splatimation (100–400), MapTiler (100 locked), FUTURE3D (100–400), Matt1Up [A] (ISO 100 throughout, Mini 5 Pro). Counter-view: GIJA (auto ISO). Postshot and Reflct say noise is tolerated better than blur. | Splatimation, MapTiler, [MavicPilots Matt1Up](https://mavicpilots.com/threads/four-full-photogrammetry-datasets-free-%E2%80%94-4-909-images-86-gb-downtown-chicago-a-tree-two-commercial-buildings.157396/) (13 Sep 2026), [Postshot](https://www.jawset.com/docs/d/Postshot+User+Guide/Capturing+Guidelines) | **Medium-high.** The digest's ISO 100–400 is now sourced. The real rule is "shutter first, ISO second". |
| **Aperture** | Fixed f/1.8 on the Mini 5 Pro, so there is nothing to set (Postshot's "small aperture" advice can't apply) | 1 (Kewo notes the fixed f/1.8; DJI spec) | Kewo | n/a |
| **Exposure mode** | Manual / Pro, locked before take-off ("auto drifts between frames"). If you must use auto, AE-lock it. | 6: Splatimation, MapTiler, One3D, Kewo, CVxTz [A], GIJA (fixed shutter + AE padlock) | as above | High |
| **White balance** | Fixed: ~5500 K sun / ~6500 K cloud, never auto | 4: MapTiler, Kewo (same numbers), Splatimation ("fixed, never auto"), Geofront | MapTiler, Kewo, Splatimation, [Geofront](https://geofront.eu/splatting_guide/) | High (GIJA dissents: auto WB) |
| **Focus** | Manual focus: infinity, or focus on the ground at waypoint 1 then switch to MF (grids). Autofocus is OK on close orbits and facades (Kewo). | 3: MapTiler, Kewo, Geofront | MapTiler, Kewo, Geofront | Medium-high |
| **Zoom / modes** | Fixed 1× (no 2× tele crop), 4:3, no HDR or Night modes | 3: MapTiler (fixed zoom), Kewo (1×, no HDR/Night), GIJA (4:3, verify 8192×6144 or 4096×3072) | MapTiler, Kewo, GIJA | High |
| **Ground speed (moving capture)** | **3–5 m/s** for photo grids and orbits. 2–3 m/s for small drones without a mechanical shutter (One3D). **1–2 m/s for video** (Splatimation). Also reduce rotation speed: CVxTz [A]: *"lower your max rotation and movement velocities."* | 7: MapTiler, One3D, FUTURE3D, Teleport (3–6), Splatimation (video 1–2), ODM forum jstroup [A] (~3 m/s, Mavic 2 Pro), CVxTz [A] | MapTiler, Splatimation, [ODM forum](https://community.opendronemap.org/t/analysis-of-rolling-shutter-options/19136) (30 Jan–3 Feb 2024), [r/GS 1uugct0](https://www.reddit.com/r/GaussianSplatting/comments/1uugct0/open_source_gaussian_splatting_recipe_with_a/) | Medium. Many Mini-class users stop per photo instead (next row, and §2). |
| **Stop-per-photo (rolling shutter)** | On rolling-shutter Minis, **pause at each photo** (or fly very slowly) unless you will model rolling shutter in processing | 5: Skyplanr (and its developer on Reddit: *"the planner stops for every photo, which is slower than shooting at 3-6 m/s but keeps rolling-shutter cameras like the Air 3S sharp"*), Propeller (Hover and Capture), ODM's smathermather, commanderjarak [A] (*"Best bet would be to either fly it incredibly slowly, or set it to pause flight to take each photo."*), bstenny [A] (*"Pix4D capture has a "safe mode" that will stop at every photo"*). NilsTillander [A] on the Mini 4 Pro: *"It also does not have a mechanical shutter, and rather a lot of rolling shutter effect."* Dissent: mtcwby [A] (*"Stopping won't matter then"* at 1/1000), and a deleted user who corrects rolling shutter in processing (Mini 3). | [Skyplanr](https://skyplanr.com/guides/dji-fly-mapping), [r/GS 1xjs0nf](https://www.reddit.com/r/GaussianSplatting/comments/1xjs0nf/i_built_a_waypoint_planner_for_dji_drones_do_its/), [r/UAVmapping 1jiaip4](https://www.reddit.com/r/UAVmapping/comments/1jiaip4/mini_4_pro_msdk_for_mapping/), [r/UAVmapping 172dx2q](https://www.reddit.com/r/UAVmapping/comments/172dx2q/what_software_to_use_for_drone_mapping_and/), [ODM forum](https://community.opendronemap.org/t/analysis-of-rolling-shutter-options/19136) | Medium-high (my readout arithmetic in §2 sides with stopping; mtcwby's view conflates blur with skew) |
| **Photos vs video** | **Interval stills preferred** (sharper, per-frame GPS). Video works for orbits and small scenes with SRT subtitles on. | Stills: Teleport, Splatimation, One3D, FUTURE3D, Kewo, BigSpud94 [A] (*"higher quality photos would produce, ultimately a better 3D splat"*). Video fine: MapTiler, Sonnyc56, CptCaramack, BrainIesss, MeowNet [A] | [Teleport](https://get.teleport.varjo.com/product-pages/drone-capture-guide), MapTiler, [r/GS 1mmhtjt](https://www.reddit.com/r/GaussianSplatting/comments/1mmhtjt/tips_for_doing_dron_gaussian_splatting/), [r/GS 1mtj5wj](https://www.reddit.com/r/GaussianSplatting/comments/1mtj5wj/full_tree_attempt_shot_with_dji_air_2s/) | Medium-high for stills |
| **Video frame rate and extraction** | Record at **~25 fps** (not 50–60), then **extract 2–3 fps** (or the best frame per 0.5 s) for training | Record: CptCaramack [A] (*"Put it into 25 FPS if you're going to use video, I have found with 50-60fps the motion blur can bring in more atmospheric noise"*); TheRealVRLP [A] (OP) got ~1.5k frames at 60 fps, too many. Dissent: MapTiler (4K60). Extract: 4 — Postshot (*"typically use only 2-3 FPS"*), Reflct (best frame per 0.5 s), BrainIesss [A] (*"use ffmpeg to split into 2fps frames (900 images in this case)"*), dotcommer1 [A] (~3 fps) | [r/GS 1mmhtjt](https://www.reddit.com/r/GaussianSplatting/comments/1mmhtjt/tips_for_doing_dron_gaussian_splatting/), [r/GS 1mtj5wj](https://www.reddit.com/r/GaussianSplatting/comments/1mtj5wj/full_tree_attempt_shot_with_dji_air_2s/), [r/GS 1wro158](https://www.reddit.com/r/GaussianSplatting/comments/1wro158/looking_for_guidance_poor_results_combining/), [Postshot](https://www.jawset.com/docs/d/Postshot+User+Guide/Capturing+Guidelines), [Reflct](https://docs.reflct.app/capturing_gaussian_splats) | Medium-high for 2–3 fps extraction; frame rate itself is split (§2) |
| **GPS priors (EXIF / SRT)** | Use drone GPS as SfM pose priors. For video, write SRT GPS into each frame's EXIF and select frames by telemetry. Trust SRT position more than SRT yaw. | 4: OosAvocate65 [A] (*"Write the GPS into each frame's EXIF before SfM."*; *"Drive frame selection from the telemetry instead of fixed-interval extraction."*; *"trust the GPS position more than the SRT gimbal yaw. The yaw field can be noisy"*), padwyatt [A] (*"We make extensive use of the GPS priors for alignment and partitioning"*), MapTiler (SRT pairs GPS and camera angle with frames), Teleport (GPS tags give pose estimation "a strong head start") | [r/GS 1uugct0](https://www.reddit.com/r/GaussianSplatting/comments/1uugct0/open_source_gaussian_splatting_recipe_with_a/), [r/GS 1tc9vy3](https://www.reddit.com/r/GaussianSplatting/comments/1tc9vy3/anyone_here_regularly_pushing_past_50m_splats/), MapTiler, Teleport | High |
| **Light** | **Overcast is best.** If sunny, fly near midday (short shadows). Avoid moving cloud shadows. | 5: Splatimation, MapTiler, Kewo, Skyplanr, One3D. Dissent: Polycam and GIJA (morning or late afternoon) | Splatimation, MapTiler, Kewo, Skyplanr | Medium-high |
| **ND filters** | **Leave them off** (they force slow shutters) | 1 explicit (Splatimation≡Teleport). Implied by every "fastest shutter, lowest ISO" source. | Splatimation | Medium (only one explicit source, but nobody argues for ND in stills) |
| **Wind** | Calm. Kewo: <~8 m/s; Skyplanr: <~6 m/s; GIJA: <5 m/s. Moving foliage = ghosts. | 6 (Kewo, Skyplanr, GIJA, Splatimation, Matt1Up [A]: tree aligned 807/812 only because leaves were "completely still", Jeepguy675 [A]: *"Trees are nearly impossible due to wind. Find a perfectly still day and you'll have perfection."*) | Kewo, Skyplanr, GIJA, Matt1Up, [r/GS 1mtj5wj](https://www.reddit.com/r/GaussianSplatting/comments/1mtj5wj/full_tree_attempt_shot_with_dji_air_2s/) | High |
| **File format** | JPEG is fine and simplest (EXIF GPS intact). RAW only if you'll develop it consistently. | JPEG: One3D, GIJA, Kewo, Polycam. RAW/flat: Splatimation, Geofront (if ISO is high). | Kewo, GIJA, Splatimation, Geofront | Medium (split, see §2) |
| **Image count** | Building: 500–800 photos (8–15 min). Large site: 1,200+. ~1,000–4,000 photos per km² (Teleport). DroneDeploy beta: <1,000 per job, trim to 400–600 sharp. Heavy users go much higher: CptCaramack [A] *"(like 3-5k)"*; padwyatt [A] reports a 62M-splat scene from ~7.8–8k 5K images. | 3 vendor + 2 [A] | Splatimation, Teleport, DroneDeploy, [r/GS 1mmhtjt](https://www.reddit.com/r/GaussianSplatting/comments/1mmhtjt/tips_for_doing_dron_gaussian_splatting/), [r/GS 1tc9vy3](https://www.reddit.com/r/GaussianSplatting/comments/1tc9vy3/anyone_here_regularly_pushing_past_50m_splats/) | Medium. Hardware caps bite: OP saw Postshot top out near ~1.5k images on an RTX 3070, and PuffThePed [A]: *"I have a 5090 and having a hard time going past 25m splats (with 1SH)"*. |
| **Cull bad frames** | Drop blurred, flared and occluded frames; they hurt more than they help | 4: Postshot, Reflct, DroneDeploy, Teleport. Dissent: GIJA ("include all images", for ortho mapping) | Postshot, Reflct, DroneDeploy | High (for splats) |
| **Sky masking** | Mask the sky before SfM when frames are sky-heavy (floaters, sky bleed) | 2 retrieved + 1 snippet: Maliander_80 [A] (*"in recordings with a high percentage of sky it's essential to mask out the sky with SAM3 for SfM."*; for sky bleed, *"turning on the normal maps option gets rid of most of those for me."*), 3DGS Viewers (sky-heavy frames cause artefacts); LichtFeld discussion (search snippet only) | [r/GS 1wro158](https://www.reddit.com/r/GaussianSplatting/comments/1wro158/looking_for_guidance_poor_results_combining/), [3DGS Viewers](https://www.3dgsviewers.com/learn/guide/drone) | Medium |
| **Aerial + ground merge** | If combining drone and ground footage gives poor results, reconstruct the two **separately** and align the splats afterwards | 1 [A]: Rich-Bodybuilder2973 (*"reconstructing the aerial and ground footage separately, then aligning the two resulting splats."*, via Splat Aligner). Contrast with Teleport's single-reconstruction "bridge" descent (§2). | [r/GS 1wro158](https://www.reddit.com/r/GaussianSplatting/comments/1wro158/looking_for_guidance_poor_results_combining/), Teleport | Low-medium (single anecdote) |

**Bottom line on the digest's two flagged numbers:**
- **Overlap 75–85 %:** supported by roughly 10 independent guides, with 80/70 the modal value.
- **ISO 100–400:** supported by roughly 5, but subordinate to "fast shutter first".

---

<a id="p2-3"></a>

## 2. Points of disagreement

1. **How much overlap.** Postshot is the outlier:
   - Postshot: *"Aim for about 30-50% overlap between images. Less overlap may cause unstable reconstruction, while more overlap may not improve the reconstruction while still taking time to process."* ([Postshot Capturing Guidelines](https://www.jawset.com/docs/d/Postshot+User+Guide/Capturing+Guidelines), n.d.).
   - Reflct: *"datasets with greater than 80% overlap between images can lead to overfitting"* ([Reflct docs](https://docs.reflct.app/capturing_gaussian_splats), n.d.).
   - Splatimation ("85/80 is worth it"), FUTURE3D and Altamira (85/80) push higher.

   Read: Postshot's advice targets handheld or video sequences. For aerial grids nobody else goes below ~70/60. Practical middle ground: **80/70, then thin frames in processing if training is slow.**
2. **Stop-per-photo vs continuous capture (rolling shutter).** No mechanical shutter on the Mini 5 Pro.
   - **Stop at every photo:** Skyplanr (*"without a mechanical shutter a photo taken while moving is smeared or warped"*; hovering means *"1/100 s or faster is enough"*), Propeller ("Hover and Capture"), and ODM maintainer smathermather (*"No need to use rolling shutter if you stop for each photo… it… reduces accuracy"*, [ODM forum](https://community.opendronemap.org/t/analysis-of-rolling-shutter-options/19136), 31 Jan 2024).
   - Reddit adds to the stop camp: commanderjarak [A] (*"set it to pause flight to take each photo"*), bstenny [A] (Pix4Dcapture "safe mode"), lensupthere [A] (a Litchi CSV trick that holds 5 s before each photo, for SDK drones; this does not apply to the Mini 5 Pro), and Skyplanr's developer ([r/UAVmapping 1jiaip4](https://www.reddit.com/r/UAVmapping/comments/1jiaip4/mini_4_pro_msdk_for_mapping/), [r/UAVmapping 172dx2q](https://www.reddit.com/r/UAVmapping/comments/172dx2q/what_software_to_use_for_drone_mapping_and/), [r/GS 1xjs0nf](https://www.reddit.com/r/GaussianSplatting/comments/1xjs0nf/i_built_a_waypoint_planner_for_dji_drones_do_its/)).
   - **Keep moving with interval shots:** Kewo ("the drone never stops mid-line"), Pix-Pro, MapTiler, Splatimation and Teleport (3–6 m/s), relying on a fast shutter plus software RS compensation. On Reddit, mtcwby [A] says at 1/1000 *"Stopping won't matter then and the ISO isn't going to be that high either in normal lighting"*. A deleted r/UAVmapping user [A] claims *"I can get accuracies to 10mm with the mini 3, just have to adjust the photos to account for the rollng shutter"*.
   - **[D] Why a fast shutter alone doesn't fix this.** ODM's measured **Mini 4 Pro** readout (proxy; the Mini 5 Pro isn't in ODM's database) is ~16–21 ms at 12 MP and ~43–58 ms at 48 MP ([ODM PR #1859](https://github.com/OpenDroneMap/ODM/pull/1859); [rollingshutter.py](https://github.com/OpenDroneMap/ODM/blob/master/opendm/rollingshutter.py)).
     - At 5 m/s and 20 ms the drone moves ~10 cm during readout, ≈5 px of skew at 2.1 cm GSD.
     - At 50 MP (~50 ms, ~1.1 cm GSD) it is ≈20+ px.
     - The shutter speed only controls blur, not this skew.
   - ODM's own forum notes readout changes by capture mode (Mini 3 Pro: ~26 ms at 12 MP vs ~60 ms at 48 MP, quoted from ODM issue #1500 in the thread above).
3. **12 MP vs 50 MP on the Mini 5 Pro.**
   - **For 12 MP:**
     - Skyplanr: *"a quad-Bayer sensor resolves about 12 MP of real detail"*.
     - Kewo: 12 MP for grids, "less noise", 2 s interval.
     - Matt1Up [A, posted under the Mini 5 Pro prefix, camera FC9313]: *"4096 × 3072 native sensor readout. Not the higher-megapixel interpolated mode: that invents texture, and a solver treats invented texture as real observations."*
   - **For 50 MP:** GIJA (50 MP, 5 s interval), AutoWaypoints, Altamira (plans at 50 MP).
   - **In between:** Kewo allows 50 MP for close orbits and facades with a photo at each waypoint.
   - Note the readout penalty in item 2: 50 MP plus motion is the worst case.
4. **50 MP interval: 5 s or 2 s?**
   - Kewo, GIJA and the DJI spec say timed shot is **5 s at 50 MP** (2 s at 12 MP).
   - Altamira's measured Mini 5 Pro data says *"Minimum interval between photos at 50 MP: about 2 s"*.
   - Unresolved. Test on the controller.
5. **Exposure automation.** Most sources lock everything manually. GIJA: fixed shutter but *"let ISO and white balance run on auto"*. Reflct (bilateral-grid processing) says dynamic ISO is OK. MapTiler: *"auto mode on 4K+ video works well too"* if zoom and speed are fixed.
6. **Time of day.** Overcast or midday (Splatimation, MapTiler, Kewo, Skyplanr, One3D) vs *"morning or late afternoon gives softer light"* (GIJA, ortho-focused; Polycam similar). For splats, long moving shadows get baked in, so the majority view fits better.
7. **Dewarp on or off.** Splatimation/Teleport: "Turn dewarp on". One3D: off. Most SfM tools model distortion themselves, so on balance leave it off for COLMAP-style pipelines (my inference; unresolved in sources).
8. **RAW vs JPEG.** Splatimation: RAW or a flat profile. Kewo, GIJA, One3D: JPEG (Kewo: RAW only if you will develop it).
9. **Video frame rate.**
   - CptCaramack [A]: *"Put it into 25 FPS if you're going to use video, I have found with 50-60fps the motion blur can bring in more atmospheric noise"* (r/GS 1mmhtjt, ~1 yr old).
   - MapTiler: "4K+ @ 60 fps".
   - Postshot: *"Use the lowest available framerate. Postshot will typically use only 2-3 FPS"*.
   - Reflct: extract the best frame per 0.5 s.

   Higher fps allows a faster shutter (1/1000) without judder mattering. What matters is the extracted rate (~2 fps).
10. **Oblique angle.** −45 to −60 (MapTiler), 45° forward-down crosshatch (Teleport, per Skyplanr's paraphrase), −60 (Kewo), −70 (Skyplanr default for photogrammetry), 30–45° (DroneDeploy). Everyone agrees *some* tilt; the exact angle is taste.
11. **Orbit geometry.**
    - Constant standoff (Skyplanr's old preset) vs descending, widening loops judged by frame share (Splatimation/Teleport: building fills 10–40 % high → 50–75 % low; *"Never let it fill the whole frame"*).
    - CptCaramack [A]: *"do an orbit or two from pretty far away to get rid of atmospheric artifacts and floating stuff close to the subject."*
12. **One reconstruction or two (aerial + ground).** Teleport advises a slow interval-shooting "bridge" descent so ground and aerial images merge in one solve. Rich-Bodybuilder2973 [A] prefers *"reconstructing the aerial and ground footage separately, then aligning the two resulting splats."* ManexFx [A] suggests matching help instead: *"Try loma-b feature extraction with brute force matching."* ([r/GS 1wro158](https://www.reddit.com/r/GaussianSplatting/comments/1wro158/looking_for_guidance_poor_results_combining/)).
13. **360 drone vs camera drone.** OosAvocate65 [A] aligned 7k 360-derived images in COLMAP, but Feeling-Echidna4240 [A] doubts *"whether the resolution of the 360 footage is sufficient for highly detailed splats"*, and BigSpud94 [A] chose the Mini 5 Pro over an Antigravity A1. This is not relevant unless you buy a 360 drone.
14. **Point-cloud initialisation.** inception_man [A]: *"If you have the mesh, did you try to create a pointcloud from this instead of using the reconstruction one? It sometimes results in cleaner models with fewer floaters."* ([r/GS 1mtj5wj](https://www.reddit.com/r/GaussianSplatting/comments/1mtj5wj/full_tree_attempt_shot_with_dji_air_2s/)). This could apply to BC LiDAR initialisation, but the 31 Oct digest found raw-LiDAR initialisation can lower scores.

---

<a id="p2-4"></a>

## 3. Mini 5 Pro-specific notes and automation apps

<a id="p2-5"></a>

### Hard facts about the platform
- **There is no third-party flight app.**
  - DJI's MSDK v5 doesn't support the Mini 5 Pro ([MSDK issue #810](https://github.com/dji-sdk/Mobile-SDK-Android-V5/issues/810); the issue page timed out on re-fetch, so the claim rests on the search snippet plus the next two sources).
  - Dronelink lists "DJI Mini 5 / 5 Pro: Not supported" ([Dronelink download page](https://www.dronelink.com/download), read today).
  - Kewo: *"DJI's Mobile SDK stops at the Mini 4 Pro"*.
- **Every automated mission is a DJI Fly Waypoint KMZ.** You load it by replacing a placeholder route file, at `Android/data/dji.go.v5/files/waypoint/<ID>/<ID>.kmz` on the RC 2 or an Android phone; iPhone doesn't expose the files ([Kewo](https://kewocorp.com/tools/aerial3d-waypoints/)). Limits and quirks:
  - About 200 waypoints per flight, and no resume after a battery swap (Skyplanr).
  - Don't re-save the route in DJI Fly (Kewo).
  - Heights are relative to take-off and there is **no terrain follow** (Skyplanr, Altamira, Kewo).
  - **Corner rounding (DJI waypoint smoothing).** *"Curves dip"*: DJI Fly smooths between waypoints (Kewo). p00psicle [A] on a nadir grid: *"The line of travel between waypoints gets smoothed/rounded out. So I end up with a bunch of figure 8 paths overlapping."* and *"The drone itself seems to have a linear rotation between waypoints."* The suggested fix: *"Possible solution is to add a waypoint every few feet like WaypointOS does."* ([r/GS 1vbpx1i](https://www.reddit.com/r/GaussianSplatting/comments/1vbpx1i/made_a_drone_capture_guide_for_3dgs/), 2 Aug 2026). Plan short turn-around legs past the area edge, densify straight lines, and set heading and gimbal at every waypoint (Kewo already does this for orbits) [D].
- **DJI Fly ignores WPML distance and time triggers.** Start Timed Shot by hand when the drone reaches waypoint 1 (wesbarris and vico on the [Litchi forum](https://forum.flylitchi.com/t/dji-mini-5-pro-photo-interval-setup/28726), 29 Sep and 2 Oct 2026; Kewo; Skyplanr).
- **Gimbal angle on obliques:** *"the gimbal did not always hold the programmed angle"*, so check the EXIF pitch (Altamira).
- **Waypoint repeatability [A]:** a MavicPilots test on a Mini 5 Pro and Mavic 3 Pro found up to ~8–10 m deviation between runs ([thread](https://mavicpilots.com/threads/dji-waypoints-repeatability-test-logs-vs-real-flight-path-mini-5-pro-mavic-3-pro.155143/)). Kewo independently says keep ≥10 m from structures on grids plus 5 m on orbits, because satellite imagery offsets are a few metres.
- **Geometry:**
  - 12 MP = 4096×3072 and 50 MP = 8192×6144 (Kewo, GIJA).
  - GSD is ~2.1 cm/px at 60 m in 12 MP, and 2 cm/px at ~57 m ([Skyplanr](https://skyplanr.com/guides/dji-fly-mapping), checked 20 Oct 2026).
  - Altamira's measured value at 50 MP is GSD ≈ 0.0185 × H cm (1.11 cm at 60 m), with a footprint ≈ 1.51H × 1.14H.
  - *Correction to the 31 Oct digest:* its "~2.2 cm @ 60 m (12 MP)" assumed a 4000 px width; use **2.1 cm**.
- **Orbit trick:** after a recent update the Mini 5 Pro can run **Timed Shot during POI tracking**, giving hands-off orbital scans. Pix-Pro's tips:
  - do a dry run to check centring;
  - use a 2 s interval;
  - aim for ≥36 photos per orbit.

  POI tracking has no numeric speed setting; the Hyperlapse Circle mode does ([Pix-Pro](https://www.pix-pro.com/blog/dji-mini-5-pro-poi-photogrammetry), 30 Jul 2026).
- **Rolling-shutter readout:** not published or measured for the Mini 5 Pro. ODM's default when a camera is unknown is 30 ms (rollingshutter.py). You could measure it with [ODM RSCalibration](https://github.com/OpenDroneMap/RSCalibration) (an LED rig).
- **Mini 5 Pro splat in the wild [A]:** p00psicle's excavator scan: *"Captured with DJI Mini 5 Pro"*, COLMAP poses from RealityScan 2.2, gsplat training and cleanup in Houdini 22. No comments and no capture settings ([r/GS 1uzobc1](https://www.reddit.com/r/GaussianSplatting/comments/1uzobc1/excavator_drone_scan_first_timer/), 18 Jul 2026). In a buying-advice thread, the OP chose the Mini 5 Pro with planned photo missions over a 360 drone for building splats ([r/GS 1sj1cf8](https://www.reddit.com/r/GaussianSplatting/comments/1sj1cf8/looking_for_drone_advice_before_buying/), Apr 2026). The removed Mini 5 Pro test thread (1o04xk3) has no usable settings in its comments.
- **Free test data:** Matt1Up's Mini 5 Pro-tagged building scans (1,346 images, COLMAP poses, CC BY 4.0) are a good dry run for your pipeline before flying Kaslo ([MavicPilots](https://mavicpilots.com/threads/four-full-photogrammetry-datasets-free-%E2%80%94-4-909-images-86-gb-downtown-chicago-a-tree-two-commercial-buildings.157396/), 13 Sep 2026; HF dataset `Matt1up/drone-building-scans`).

<a id="p2-6"></a>

### Planners that output DJI Fly KMZ for the Mini 5 Pro
| Tool | What it does for splats | Notes | Link |
|---|---|---|---|
| **Kewo Aerial3D Waypoints** (free, browser) | "3D site package": nadir grid + −60° oblique cross-grid + 2-ring orbits + facade scan; photo-footprint preview | Terrain check uses 90 m Copernicus data, which is too coarse for Kaslo slopes, so supply your own heights. Has an imagery-offset correction (you can measure it against BC LiDAR). | https://kewocorp.com/tools/aerial3d-waypoints/ |
| **Skyplanr** | Stop-per-photo grids, footprint-following oblique rings, stacked orbits; reads lidar terrain (NO/US/NL/FR/DE; "estimates elsewhere", so Canada isn't listed) | Self-promo [V]. Adding a Teleport-style splat preset (Reddit, 1 Nov 2026). | https://skyplanr.com/guides/dji-fly-mapping |
| **Teleport drone planner** | Teleport's splat recipe (loops + cascades + crosshatch) | Works with "select DJI drones" only (sebgr1, r/GS 1vbpx1i) | https://drone3dcapture.com/ |
| **Litchi Hub** | Plan in Litchi Hub, export to DJI Fly; sets speed from the photo interval | Start the interval manually (Litchi forum) | https://forum.flylitchi.com/t/dji-mini-5-pro-photo-interval-setup/28726 |
| **GIJA Maps** | Free grid KMZ planner, plus paid processing | Mapping-oriented (auto ISO/WB, "include all images") | https://gijamaps.com/guide/mapping-mission-mini-5-pro |
| **AutoWaypoints / MavicMapper / Pixpro Waypoints** | Multi-angle missions (AutoWaypoints), offline planner (MavicMapper), precise repeatable orbits (Pixpro) | Not tested | https://autowaypoints.com/drones/dji-mini-5-pro-photogrammetry-gaussian-splatting · https://www.mavicmapper.jk4u.net/drones/dji-mini-5-pro/ · https://www.pix-pro.com/blog/pixpro-waypoints-how-to |
| **WayPointMap** | Mini-class waypoint missions | Mentioned on r/UAVmapping and r/photogrammetry for Mini 4 Pro; one OP called the Pixpro/WayPointMap combo *"quite buggy"* [A]. Not tested on the Mini 5 Pro. | [r/UAVmapping 1jiaip4](https://www.reddit.com/r/UAVmapping/comments/1jiaip4/mini_4_pro_msdk_for_mapping/) |
| **DIY (Altamira method)** | Script the WPML yourself from a DJI-saved template; compute heights from a DTM | Altamira explicitly suggests having an AI write the script, which is a natural fit with your BC 1 m DTM | https://altamiradrones.com/guides/planning-flights-dji-mini-5-pro/ |

---

<a id="p2-7"></a>

## 4. Revised field checklist — Lucas / Mini 5 Pro / Kaslo
(This supersedes the capture section of the 31 Oct digest. Source tags are in brackets.)

**Before the day**
1. **Plan heights from the BC 1 m DTM, not the take-off point.** Use waypoint height = desired AGL + (DTM ground elevation − take-off elevation) [Altamira]. Take off from the lowest practical point so no waypoint goes near zero [Altamira]. On Kaslo's slopes a "60 m" route over a hillside could otherwise be far lower AGL [D].
2. **Clearance buffer:** ≥10–12 m over trees and structures on grids, and +5 m on orbits. This covers waypoint repeatability of ~8–10 m [A, MavicPilots], imagery offset [Kewo] and *"curves dip"* between waypoints [Kewo]. Use BC LiDAR canopy heights (DSM − DTM) to set it.
3. **Mission set per site** [Kewo, Splatimation, MapTiler]:
   - (a) nadir grid ~50–70 m AGL at 80/70;
   - (b) crossed oblique grid ~40–45 m AGL at −45° to −60°, also 80/70;
   - (c) **3–6 orbits per key structure** at stepped heights and distances, ≥36 photos per ring (more on close rings). Follow the Teleport loop geometry: building ~50–75 % of frame on the low loop down to ~10–40 % on the high one, tilt 10–20° low to 30–45° high, and the high loop ~3–5× building size [Teleport via Skyplanr paraphrase; CptCaramack A: 4–6 orbits];
   - (d) **1–2 distant orbits** with roughly the top quarter of the frame on horizon or sky, to tie in context and suppress floaters [A, CptCaramack; A, MeowNet];
   - (e) if you add ground photos, either fly a short "bridge" descent [Teleport] or plan to reconstruct aerial and ground separately and align afterwards [A, Rich-Bodybuilder2973].
4. **Capture mode decision** [§2 item 2]:
   - Default: **photo-at-each-waypoint (stop-and-shoot)** for orbits and small grids. This avoids rolling-shutter skew, and 1/500–1/1000 is plenty when hovering.
   - For big grids where stopping is too slow: **12 MP Timed Shot at 2 s, ≤5 m/s** (Kewo sets speed so 2 s gives your overlap), and enable RS compensation in processing.
5. **Beat corner rounding:** add extra waypoints along straight grid lines and extend lines past the area edge so turns happen outside it. Check the previewed path in DJI Fly [A, p00psicle; Kewo]. Split into ≤200-waypoint files (densifying eats into this), each starting at ≥95 % battery, all from the **same take-off spot** [Kewo, Skyplanr].
6. **Dry run your pipeline** on Matt1Up's Mini 5 Pro building dataset.

**Camera (set once, never change mid-site)** [Splatimation, MapTiler, Kewo, One3D]
- Pro/Manual mode, **12 MP 4:3** for grids. 50 MP only for stop-and-shoot close orbits and facades, if at all [Kewo; Matt1Up A; Skyplanr].
- Fire a test frame and check its dimensions: 4096×3072 or 8192×6144 [GIJA].
- **Shutter 1/1000 s** (1/2000 in bright sun); 1/500 is OK only when hovering.
- **ISO 100**, allowed up to ~400. If light is short, raise ISO before you slow the shutter [Splatimation, Postshot].
- Aperture is fixed f/1.8, so nothing to do.
- **WB fixed:** 5500 K sun or 6500 K overcast.
- **Focus:** focus on the ground at waypoint 1, then **MF** (or MF ∞) for grids. AF is acceptable for close orbits [Kewo].
- 1× zoom, no HDR or Night mode, no ND filter [Kewo, Splatimation].
- Format: JPEG (keeps GPS). Add RAW only if you'll batch-develop identically.
- Dewarp: off for COLMAP/RealityScan pipelines (sources split).
- If shooting video instead: 4K at **25 fps** (not 50–60) [A, CptCaramack], 1/1000 s, **Video Subtitles (SRT) ON**, 1–2 m/s with low max rotation speed [A, CVxTz], then extract **2–3 fps** (or the best frame per 0.5 s) [Postshot, Reflct; A, BrainIesss, dotcommer1]. Use orbit or Hyperlapse Circle for loops [A, Sonnyc56, MeowNet].

**Conditions**
- **Overcast is ideal.** If sunny, fly midday ±2 h. Avoid patchy cloud shadows [Splatimation, MapTiler, Kewo, Skyplanr].
- Wind under ~5–6 m/s, and calmer near trees: conifers moving at Kaslo will ghost [Skyplanr, GIJA, Matt1Up A].
- Kootenay Lake: water and fresh snow are featureless, so keep shoreline, docks and rocks in every frame [MapTiler].

**On site**
- Fly nadir → oblique → orbits back-to-back in similar light [Kewo].
- Start Timed Shot manually at waypoint 1 and stop it after the last one [Litchi forum, Kewo].
- After each flight spot-check sharpness and the EXIF gimbal pitch on obliques [Altamira].

**Processing**
1. Cull blurred, flared and occluded frames [Postshot, Reflct, DroneDeploy].
2. **SfM:**
   - Use COLMAP (4.2 has GLOMAP built in, per the digest) with **GPS priors from EXIF**. For video, write SRT GPS into each frame's EXIF first and pick frames by telemetry rather than a fixed interval; trust SRT position over SRT yaw [A, OosAvocate65, r/GS 1uugct0; padwyatt uses GPS priors for alignment and partitioning, r/GS 1tc9vy3].
   - RealityScan is an alternative, but one user saw it fragment at 2k+ images while "COLMAP handles it like a champ" at 7k [A, r/GS 1vbpx1i, 31 Jul 2026; that was with 360 imagery].
3. If you flew moving, enable rolling-shutter modelling: Metashape "Rolling shutter compensation", ODM `--rolling-shutter` (set the readout manually; the Mini 5 Pro isn't in the database, so the default is 30 ms), or gsplat's RS support / 3dgs-deblur. Don't enable it for stop-and-shoot data [ODM forum, smathermather].
4. **Mask the sky before SfM** on sky-heavy frames (e.g. SAM3), and try normal maps if sky bleed persists [A, Maliander_80, r/GS 1wro158; 3DGS Viewers]. Crop far background before training.
5. Train at downscaled resolution (e.g. factor 2) after full-res SfM [LichtFeld CLI wiki, search snippet only, not opened].
6. Register to BC LiDAR **before** using it as a depth prior; misaligned LiDAR depth hurts 3DGS (see the 31 Oct digest, Zhao et al.).
7. If aerial + ground won't merge in one solve, reconstruct them separately and align the splats, or try LoMa-B features with brute-force matching [A, r/GS 1wro158].
8. Budget GPU memory: one user reports a 5090 struggling past ~25M splats (1 SH) in LichtFeld Studio and Brush [A, r/GS 1tc9vy3].

---

<a id="p2-8"></a>

## 5. Sources (retrieved 1 Nov 2026 unless noted; post or page dates in brackets)

**Forums and Reddit (anecdotes)**
- r/GaussianSplatting, "Made a drone capture guide for 3DGS" (sebgr1, Teleport employee; comments from EggMan28, OosAvocate65, p00psicle and others) [31 Jul–5 Aug 2026]: https://www.reddit.com/r/GaussianSplatting/comments/1vbpx1i/made_a_drone_capture_guide_for_3dgs/
- r/GaussianSplatting, "Tips for doing drone Gaussian splatting" (TheRealVRLP, Sonnyc56, CptCaramack) [10 Aug 2025]: https://www.reddit.com/r/GaussianSplatting/comments/1mmhtjt/tips_for_doing_dron_gaussian_splatting/
- r/GaussianSplatting, "I built a waypoint planner for DJI drones…" (New-Cake8743 = Skyplanr, self-promo; Darpo) [30 Oct–1 Nov 2026]: https://www.reddit.com/r/GaussianSplatting/comments/1xjs0nf/i_built_a_waypoint_planner_for_dji_drones_do_its/
- r/GaussianSplatting, "Open source gaussian splatting recipe with a beginner drone" (CVxTz, OosAvocate65, disgruntledempanada) [12–13 Jul 2026]: https://www.reddit.com/r/GaussianSplatting/comments/1uugct0/open_source_gaussian_splatting_recipe_with_a/ (repo: https://github.com/CVxTz/gaussian_splatting_recipe)
- r/GaussianSplatting, "Excavator drone scan first timer" (p00psicle, Mini 5 Pro) [18 Jul 2026]: https://www.reddit.com/r/GaussianSplatting/comments/1uzobc1/excavator_drone_scan_first_timer/
- r/GaussianSplatting, "Looking for drone advice before buying" (BigSpud94 and others) [12 Apr–28 Jul 2026]: https://www.reddit.com/r/GaussianSplatting/comments/1sj1cf8/looking_for_drone_advice_before_buying/
- r/GaussianSplatting, "DJI Mini 5 PRO – gaussian splatting test": **post removed by Reddit's filters; comments have no settings**: https://www.reddit.com/r/GaussianSplatting/comments/1o04xk3/dji_mini_5_pro_gaussian_splatting_test/
- r/UAVmapping, "What software to use for drone mapping and stopping for each photo?" (mtcwby, bstenny, lensupthere and others) [~3 yrs old]: https://www.reddit.com/r/UAVmapping/comments/172dx2q/what_software_to_use_for_drone_mapping_and/
- r/UAVmapping, "Mini 4 Pro + MSDK For Mapping" (NilsTillander, commanderjarak and others) [~2 yrs old]: https://www.reddit.com/r/UAVmapping/comments/1jiaip4/mini_4_pro_msdk_for_mapping/
- r/GaussianSplatting, "Full Tree attempt, shot with DJI Air 2S" (BrainIesss, Jeepguy675, inception_man) [~1 yr old]: https://www.reddit.com/r/GaussianSplatting/comments/1mtj5wj/full_tree_attempt_shot_with_dji_air_2s/
- r/GaussianSplatting, "Looking for guidance – Poor results combining ground and aerial footage" (dotcommer1, Maliander_80, ManexFx, Rich-Bodybuilder2973) [~1 mth old]: https://www.reddit.com/r/GaussianSplatting/comments/1wro158/looking_for_guidance_poor_results_combining/
- r/GaussianSplatting, "Anyone here regularly pushing past 50M splats from drone captures" (sebgr1 promo; padwyatt, PuffThePed, fattiretom/Pix4D) [~6 mths old]: https://www.reddit.com/r/GaussianSplatting/comments/1tc9vy3/anyone_here_regularly_pushing_past_50m_splats/
- r/dji, "Used my Air 3 to 3D capture an entire neighborhood" (MeowNet, Teleport) [~2 yrs old]: https://www.reddit.com/r/dji/comments/1kgdj29/used_my_air_3_to_3d_capture_an_entire/
- r/dji, "Gaussian Splatting with drone footage" (low value) [~3 yrs old]: https://www.reddit.com/r/dji/comments/181hgxz/gaussian_splatting_with_drone_footage/
- r/photogrammetry, "Cheap drone option for photogrammetry/Gaussian splat" (SDK and app support for Minis) [~1 yr old]: https://www.reddit.com/r/photogrammetry/comments/1m74zxq/cheap_drone_option_for_photogrammetrygaussian/
- Reddit comment notes (verbatim quotes, signed-in read-only session): `work/reddit-signed-in-notes.md`
- OpenDroneMap Community, "Analysis of rolling shutter options" (jstroup, smathermather, Saijin_Naib, APOS80) [30 Jan–3 Feb 2024]: https://community.opendronemap.org/t/analysis-of-rolling-shutter-options/19136
- Litchi forum, "Dji mini 5 pro photo interval setup" (Mike_M, wesbarris, vico) [29 Sep–2 Oct 2026]: https://forum.flylitchi.com/t/dji-mini-5-pro-photo-interval-setup/28726
- MavicPilots, Matt1Up, "Four full photogrammetry datasets, free" [13 Sep 2026]: https://mavicpilots.com/threads/four-full-photogrammetry-datasets-free-%E2%80%94-4-909-images-86-gb-downtown-chicago-a-tree-two-commercial-buildings.157396/
- MavicPilots, "DJI Waypoints repeatability test — logs vs real flight path (Mini 5 Pro & Mavic 3 Pro)" (read earlier this session): https://mavicpilots.com/threads/dji-waypoints-repeatability-test-logs-vs-real-flight-path-mini-5-pro-mavic-3-pro.155143/
- MavicPilots, "Mini 3 Gaussian Splatting Guide" [1 Oct 2023]: content is an embedded video only, so nothing citable: https://mavicpilots.com/threads/gaussian-splatting-guide-a-new-way-to-photogrammetry-3d-recap.141236/
- Dronelink community, "Mini 4 Pro Capture Priority Time" (12 MP and 1/250 s advice; read earlier): https://support.dronelink.com/hc/en-us/community/posts/51166278617235-Mini-4-Pro-Capture-Priority-Time

**Vendor / practitioner guides [V]**
- Splatimation, Drone Capture Guide [n.d.]: https://splatimation.com/drone-capture.html
- Teleport (Varjo), drone capture guide [n.d.]: https://get.teleport.varjo.com/product-pages/drone-capture-guide · planner https://drone3dcapture.com/
- MapTiler, "How to capture drone data for GeoSplats" [n.d.]: https://docs.maptiler.com/guides/geosplats/drone-capture/
- One3D capture guide [n.d.; JS-rendered, read earlier]: https://www.one3d.ai/capture-guide
- THE FUTURE 3D, DJI M4E GS workflow [n.d.]: https://www.thefuture3d.com/blog/gaussian-splatting-drone-data-dji-m4e-workflow/
- Geofront, Gaussian Splatting Guide v1.0 [n.d.]: https://geofront.eu/splatting_guide/
- Postshot (Jawset), Capturing Guidelines [n.d.; 30–50 % quote re-verified via curl]: https://www.jawset.com/docs/d/Postshot+User+Guide/Capturing+Guidelines
- Reflct docs, capturing Gaussian splats [n.d.]: https://docs.reflct.app/capturing_gaussian_splats
- DroneDeploy, Gaussian Splats (beta) [updated 26 Aug 2026]: https://help.dronedeploy.com/hc/en-us/articles/36102714208023-Gaussian-Splats
- PIX4D Gaussian splatting (PIX4Dmatic) [n.d.]: https://support.pix4d.com/hc/gaussian-splatting-pix4dmatic
- Polycam drone 3D models help article (read earlier; bot wall on re-check): https://learn.poly.cam/hc/en-us/articles/30549134403860-How-to-Create-Drone-3D-Models-in-Polycam
- Propeller, Mavic 2 rolling shutter / Hover and Capture: https://help.propelleraero.com/hc/en-us/articles/19384661841815-How-to-Plan-a-2D-Photogrammetry-Mission-with-the-Mavic-2
- 3DGS Viewers, Drone guide [n.d.]: https://www.3dgsviewers.com/learn/guide/drone

**Mini 5 Pro-specific**
- Kewo Aerial3D Waypoints [n.d.]: https://kewocorp.com/tools/aerial3d-waypoints/
- Skyplanr, "Drone mapping with DJI Fly" [last checked 20 Oct 2026]: https://skyplanr.com/guides/dji-fly-mapping
- Altamira Drones, "How to plan photogrammetry flights with the DJI Mini 5 Pro" [n.d.]: https://altamiradrones.com/guides/planning-flights-dji-mini-5-pro/
- GIJA Maps, Mini 5 Pro mapping guide [n.d.]: https://gijamaps.com/guide/mapping-mission-mini-5-pro
- Pix-Pro, "DJI Mini 5 Pro: Timed Shot During POI Tracking" [30 Jul 2026]: https://www.pix-pro.com/blog/dji-mini-5-pro-poi-photogrammetry · also https://www.pix-pro.com/blog/50-megapixels, https://www.pix-pro.com/blog/quad-bayer (read earlier)
- VicVideoPic, Mini 5 Pro 50 MP quality [2026]: https://vicvideopic.com/dji-mini-5-pro-50mp-photo-quality-should-you-use-it/
- AutoWaypoints Mini 5 Pro page: https://autowaypoints.com/drones/dji-mini-5-pro-photogrammetry-gaussian-splatting
- Dronelink supported drones (Mini 5 / 5 Pro "Not supported"): https://www.dronelink.com/download
- DJI MSDK v5 issue #810 (Mini 5 Pro support; page timed out on fetch, search snippet only): https://github.com/dji-sdk/Mobile-SDK-Android-V5/issues/810

**Rolling-shutter / processing references**
- ODM rollingshutter.py: https://github.com/OpenDroneMap/ODM/blob/master/opendm/rollingshutter.py · PR #1859 (Mini 4 Pro readouts): https://github.com/OpenDroneMap/ODM/pull/1859 · RSCalibration: https://github.com/OpenDroneMap/RSCalibration
- Metashape rolling-shutter compensation notes: https://photogrammetrycommunity.github.io/metashape-expert-manual/workflow/camera-calibration/rolling-shutter-compensation/
- gsplat rolling-shutter / 3DGUT docs: https://github.com/nerfstudio-project/gsplat/blob/main/docs/3dgut.md
- LichtFeld Studio CLI wiki (resize factor; snippet only): https://github.com/MrNeRF/LichtFeld-Studio/wiki/Command-Line-Options
