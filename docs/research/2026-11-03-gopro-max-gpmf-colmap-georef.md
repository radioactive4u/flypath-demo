# GoPro Max GPMF telemetry → georeferenced COLMAP → gsplat (2026-11-03)

Scope: Lucas's 360 pipeline (GoPro Max → equirect → COLMAP → gsplat → fused with DJI Mini 5 Pro → CesiumJS 3D Tiles). This was read-only research plus a local proof under `work/gpmf-test/`. Every claim comes from a source opened this session (listed in References). Anything I couldn't confirm is marked **unverified**.

## Short answers

**Q1: COLMAP georeferencing from GoPro telemetry**
- **Native 360 support starts in COLMAP 4.1.0** (06/26/2026). That release added the `EQUIRECTANGULAR` camera model ("native reconstruction of 360 panoramic images… generally faster but less accurate than rendering perspective views", per the changelog).
  - Groundwork came earlier: 3.12.0 added rigs/panoramas, camera-ray essential matrices and the 360 example script.
  - Important spherical fixes landed in 4.2.0: tangent Sampson error, ray-based homographies, and guided matching.
  - The latest release is 4.2.1 (09/29/2026).
- **GPS can be used in two ways. Both are camera-centre based, so they don't depend on the camera model:**
  1. Priors during mapping: `pose_prior_mapper` (added in 3.11, robustness improved in 3.13, moved to the new pose-prior API in 4.0).
  2. Post-hoc similarity alignment: `model_aligner` with `--ref_images_path`/`--database_path`, `--ref_is_gps`, `--alignment_type {plane, ecef, enu, enu-plane, enu-plane-unscaled, custom}` and RANSAC `--alignment_max_error`.
- **I proved both on a real GoPro Max 360 clip with pycolmap 4.2.1 and the `EQUIRECTANGULAR` model.**
  - All 97/97 frames registered.
  - Median camera-centre-to-GPS residual was 0.10–0.11 m, with one outlier frame. See the proof section below.
- **COLMAP does not read GPMF.** I found no GPMF code in the source or changelog. You have to extract the telemetry yourself and supply it in one of three ways:
  - write it as EXIF GPS into the frames, which `feature_extractor` turns into WGS84 priors;
  - write pose priors directly with pycolmap (`Database.write_pose_prior`);
  - pass a `model_aligner` reference text file.
- **COLMAP has no rotation or heading prior.** A `PosePrior` holds a position, its covariance and an optional gravity vector. So CORI can only help through gravity (GRAV or CORI-derived "down"). Gravity is used by the global mapper/rotation averaging and gravity refinement, not by incremental registration (from my reading of the source).
- **gsplat can't consume an `EQUIRECTANGULAR` model.**
  - gsplat's COLMAP parser raises "Only perspective and fisheye cameras are supported".
  - COLMAP's undistorter copies spherical cameras through without converting them.
  - So for training, use `panorama_sfm.py`/`pycolmap.panorama` in PERSPECTIVE mode (the default). It yields a pinhole rig model and **copies the pano's GPS EXIF into every render**.
- **The `.360` file keeps the GPMF track. The exported equirect MP4 often doesn't.**
  - GoPro Player on Windows doesn't carry GPMF into the export (mapillary_tools #747).
  - Workarounds: read telemetry from the original `.360` (or `.LRV`/`.MP4`) and map it to frame times, or remux the GPMF track.
  - `.360` stores two EAC (equi-angular cubemap) strips (trek-view max2sphere).

**Q2: GPMF in Python**
- **Best fit is telemetry-parser** (Rust with Python bindings). It reads every Max stream I tested, gives scaled GPS plus GPSU epoch times, and identifies the camera as "GoPro Max". Its PyPI build is stale (0.3.0, 2024-01), but the repo is active.
- **py-gpmf-parser** wraps GoPro's own C parser. It's good for numeric streams but doesn't return GPSU strings.
- **exiftool `-ee`** is the easiest cross-check.
- **pygpmf-oz** is new, has 0 stars, and conflicts with the `gpmf` package namespace.
- **On the Max:**
  - GPS5 runs at ~18 Hz (measured 17.5–18.2 Hz).
  - GPSF, GPSP (DOP×100) and GPSU (UTC) come once per ~1 s payload.
  - CORI/IORI/GRAV come at frame rate. ACCL is ~200 Hz, GYRO ~800 Hz, MAGN ~24–25 Hz.
  - GPS9 (10 Hz, per-sample time/DOP/fix) is a HERO11+/MAX2 stream and is absent on the Max.
- **Build the trajectory as follows:**
  1. Timestamp each GPS sample on the MP4 clock (payload PTS).
  2. Interpolate to video-frame PTS.
  3. Convert to ECEF/ENU (or EPSG:2955) with pyproj.
  4. Write either a `name lat lon alt` ref file (`--ref_is_gps 1`), metric `name X Y Z` (`--ref_is_gps 0`), or CARTESIAN pose priors.

## 1. COLMAP: what exists, by version (changelog + source at main 3db6eb0)

| Version (date) | Relevant change |
|---|---|
| 3.11.0 (11/28/2024) | New pose-prior-based incremental mapper using absolute priors, e.g. GPS; new `pose_priors` DB table |
| 3.12.0 (06/30/2025) | Sensor rigs and panoramas; LLA↔UTM; essential matrix on camera rays ("Spherical Camera Support"); 360 example script; "Augment pinhole renders with GPS EXIFs of the panos"; pose-prior BA handles rigs; pose prior mapper in GUI |
| 3.13.0 (11/07/2025) | Pose prior mapper more robust to outlier priors; alignment RANSAC max_error from RMS stddev/chi-square |
| 4.0.0 (03/14/2026) | GLOMAP merged as `global_mapper`; pose priors attached to generic sensor data; gravity in pose prior; **fix sign of GPS longitude from EXIF (#3935)**; model_aligner crash fix; GPS/ENU Python API breaking cleanup |
| 4.1.0 (06/26/2026) | **`EQUIRECTANGULAR` camera model**; `panorama_sfm` can convert perspective result back to equirect, plus global mapping; gravity priors from EXIF orientation; Caspar GPU BA |
| 4.1.1 | pycolmap enum renamed `GPSTransfromEllipsoid` → `GPSTransformEllipsoid` |
| 4.2.0 (08/31/2026) | Tangent Sampson error (helps spherical); ray homographies for spherical; **fix guided matching for spherical**; **fix pose-prior alignment and scale for rigs**; fix spatial matching with missing priors / large coordinates; ns timestamps |
| 4.2.1 (09/29/2026) | Latest release; pycolmap 4.2.1 wheels cp310–cp314 on PyPI |

Notes from the source:
- **`EQUIRECTANGULAR` model.** Its params are just `w,h`, with no focal length or distortion (`sensor/models/spherical.h`).
  - The camera-models doc page doesn't list it yet; `doc/cli.rst` and the source do.
  - The incremental mapper skips focal/extra-parameter refinement for it.
- **Pose priors** (`geometry/pose_prior.h`):
  - Fields: position, 3×3 covariance, `coordinate_system` ∈ {WGS84, CARTESIAN, UNDEFINED}, and gravity.
  - `ConvertPosePriorsToENU` uses the first finite WGS84 prior as origin and **throws if coordinate systems are mixed**.
- **EXIF GPS.** `feature_extractor` reads GPS lat/lon/alt plus the Ref tags and creates a WGS84 prior only when all three are present. **Altitude is taken as ellipsoidal (WGS84).**
- **`pose_prior_mapper` flags** (exe/sfm.cc, FAQ): `--overwrite_priors_covariance`, `--prior_position_std_x/_y/_z` (default 1.0 m), `--use_robust_loss_on_prior_position`, `--prior_position_loss_scale`.
- **`model_aligner` flags** (exe/model.cc, FAQ): `--input_path`, `--output_path`, `--database_path` | `--ref_images_path` (one or the other), `--ref_is_gps` (default 1), `--merge_image_and_ref_origins`, `--transform_path`, `--alignment_type` (default custom), `--min_common_images` (default 3), `--alignment_max_error` (>0, RANSAC).
  - With `enu`, the first image's GPS is the ENU origin.
- **Caspar GPU BA** supports only SIMPLE_RADIAL/PINHOLE and has no pose priors. Don't use it for the 360 or prior path.
- **IMU.** `python/examples/visual_inertial_optimization.py` (IMU preintegration) exists on main but isn't in any release changelog: treat it as **unreleased**.

## 2. Alternatives for 360 SfM and whether GPS stays usable

| Route | What it does | GPS usable? | Notes |
|---|---|---|---|
| COLMAP `EQUIRECTANGULAR` (4.1+) | Native spherical SfM | Yes, via EXIF GPS, pycolmap priors, or model_aligner (tested) | Fastest. gsplat can't train on it directly. |
| `panorama_sfm.py` / `pycolmap.panorama` PERSPECTIVE_OVERLAPPING (default: 4 yaw steps × pitch −35/0/35, 90° hfov) | Renders pinhole rig views, then incremental or global mapper, then also writes `sparse_equirectangular` | **Yes.** Copies pano GPS EXIF IFD into every render, so priors land in the DB | Recommended for gsplat. Install with `pip install 'pycolmap[panorama]'`. Use the script that matches your COLMAP version. |
| nerfstudio `ns-process-data --camera-type equirectangular` (`images_per_equirect` 8 or 14) | Crops perspective views, then COLMAP | **No.** `equirect_utils.py` has no EXIF/GPS handling, so you'd need post-hoc alignment by mapping crop names back to frames | Crops aren't tied together as a rig (from my reading of the code) |
| SphereSfM (json87, COLMAP fork, BSD-3) | `SPHERE` camera; `--ImageReader.pose_path POS.txt`; spatial matcher; `sphere_cubic_reprojecer` to cubemaps | Yes, via its POS file | Largely superseded by upstream 4.1+. Papers: Jiang et al. 2024 IJRS |
| GLOMAP | Global SfM | Via COLMAP: standalone repo archived/deprecated; now `global_mapper` in 4.0+; uses gravity priors | |
| OpenSfM (Mapillary, BSD-2) | Has spherical cameras and GPS from EXIF | **Unverified:** I didn't open its docs this session | |
| trek-view max2sphere (Apache-2.0) | `.360` EAC frames → equirect | **No:** "resulting image frames… will not have any metadata". gopro2frames adds it back | |

## 3. GPMF on the GoPro Max: fields, rates, accuracy

From the gpmf-parser README, confirmed against the public `max-360mode.mp4` sample (firmware H19.03.01.30.00):

| Stream | Content | Rate (README / measured) | Notes |
|---|---|---|---|
| GPS5 | lat, lon, alt, 2D speed, 3D speed | 18 Hz / 17.5–18.2 Hz | SCAL [1e7,1e7,1000,1000,100]. HERO5-era README says "WGS 84" |
| GPSU | UTC time string (yymmddhhmmss.sss) | 1 Hz (per payload) | First payload was stale by ~1 s in the sample |
| GPSF | Fix: 0, 2 (2D) or 3 (3D) | 1 Hz | Sample: 3 |
| GPSP | DOP × 100 ("under 500 is good") | 1 Hz | Sample: 163–191 (DOP 1.6–1.9). **Not metres** |
| GPS9 | lat, lon, alt, 2D/3D speed, days since 2000, secs since midnight, DOP, fix | 10 Hz | HERO11+ and MAX2 only; absent on Max |
| CORI | Camera orientation quaternion "since capture start" | frame rate (~23.98 Hz) | Relative, not world. Component order is **unverified**; sample's first ≈ [0.999, −0.027, −0.033, −0.011] suggests w-first |
| IORI | Image orientation relative to body | frame rate | Identity in the sample |
| GRAV | Gravity vector | frame rate | Usable as a COLMAP gravity prior once the axis convention is mapped (**unverified** mapping) |
| ACCL / GYRO | IMU | ~198 Hz / ~789 Hz measured | |
| MAGN | Magnetometer µT | 24 Hz / ~25 Hz | MAX2 adds MNOR/OCNF magnetic north |
| DISP | 360 disparity | ~639 Hz measured | |
| PRJT | Lens projection "GPRO"/"EACO" (README); exiftool reported "FSFB" on the sample | | |

**Vertical datum (important for Cesium and BC LiDAR)**
- GoPro's maintainer said in gpmf-parser #81 that GPSA was added in HERO8 firmware v1.50 and that "previously all the GPS Enabled cameras used WGS 84, for altitude above the ellipsoid".
- The gopro-telemetry README claims "the newer cameras (Hero 8, Max…) provide the data directly as mean sea level".
- The Max sample has **no GPSA key**. Its altitude is −22.18 m at 33.1267, −117.3273 (Carlsbad coast), where the EGM96 undulation computed with pyproj is −34.68 m. If that altitude is ellipsoidal, orthometric height is ≈ +12.5 m, which is plausible. If it were MSL, it would be 22 m below sea level on land. So this older-firmware sample looks ellipsoidal (**inference**).
- **On your own clips, check whether GPSA is present.** If GPSA=MSLV, add the geoid undulation N to get ellipsoidal h (h = H + N) before COLMAP or Cesium.
  - At Kaslo, pyproj (NAD83(CSRS) → EPSG:2955+6647 CGVD2013) gives H − h ≈ +15.15 m, so N ≈ −15.15 m.
  - EGM96 MSL and CGVD2013 differ slightly. **Not quantified.**

**Accuracy**
- GPMF gives DOP and fix type only, not a metric error.
- exiftool labels GPSP/100 as "GPS Horizontal Positioning Error", but it's DOP.
- I found no official metric accuracy spec for the Max GNSS. Expect consumer-grade metres (**unverified**).
- The DJI Mini 5 Pro RTK status is **unverified** (not researched this session). Treat its EXIF GPS as consumer-grade unless confirmed.

## 4. Python tools comparison

| Tool | Repo / PyPI | Last release | Licence | Max file support | Streams read |
|---|---|---|---|---|---|
| telemetry-parser (Rust with Python bindings, Gyroflow) | github.com/AdrianEddy/telemetry-parser · pypi `telemetry-parser` | PyPI 0.3.0, 2024-01-16 (repo pushed 2026-11-03) | PyPI "MIT OR Apache-2.0"; GitHub detects Apache-2.0 | Max MP4 tested ✓; `.360`/`.LRV` untested | GPS (scaled, GPSU→epoch ms, GPSF, GPSP), Gyro, Accel, Magn, GravityVector, CameraOrientation, ImageOrientation, DISP; `normalized_imu()` |
| py-gpmf-parser (pybind11 wrapper of gopro/gpmf-parser) | github.com/urbste/py-gpmf-parser · pypi `py-gpmf-parser` | 0.1.1, 2025-08-16 | Apache-2.0 | Max MP4 tested ✓ | Any FourCC numerics (GPS5, GPSF, GPSP, CORI, IORI, GRAV, ACCL, GYRO, MAGN, DISP); **GPSU strings come back empty** |
| exiftool `-ee` | exiftool.org | 13.60 latest (13.25 tested) | Perl/Artistic-GPL | Max MP4 tested ✓ | GPS samples, GPS Date Time, DOP (mislabelled), fix, CameraOrientation, GravityVector, ImageOrientation |
| pygpmf-oz (`import gpmf`) | github.com/ozand/pygpmf-oz · pypi `pygpmf-oz` | 0.3.2, 2026-01-12 | MIT | Max MP4 tested ✓ (GPS blocks) | GPS blocks with timestamp/precision/fix; claims GPS5/GPS9 for Hero 5–13. 0 stars; **clashes with `gpmf` 0.1 namespace; its python-ffmpeg dep breaks ffmpeg-python** |
| gpmf (pygpmf) | github.com/alexis-mignon/pygpmf · pypi `gpmf` | 0.1, 2020-07-12 | MIT | untested | GPS5 → GPX (old) |
| gopro2gpx | github.com/juanmcasillas/gopro2gpx · pypi `gopro2gpx` | PyPI 0.1, 2020-04-24 (repo active 2026-09) | GPL-3.0 | untested | GPS → GPX/KML |
| gopro-overlay (dashboard) | github.com/time4tea/gopro-dashboard-overlay · pypi `gopro-overlay` | 0.134.0, 2026-05-16 | GPL-3.0-or-later | untested | GPS, IMU for overlays |
| gopro-telemetry (JS, reference) | github.com/JuanIrache/gopro-telemetry · npm | 1.2.11, 2025-10-15 | npm ISC / GitHub MIT | n/a | Everything; `ellipsoid`, `GPSPrecision`, `GPS5Fix` filters, `groupTimes: 'frames'` |
| gopro/gpmf-parser (C reference) | github.com/gopro/gpmf-parser | repo pushed 2026-08-18 | Apache-2.0 / MIT | Max samples in repo | All |
| mapillary_tools | github.com/mapillary/mapillary_tools | active (2026-11-03) | BSD-2 | README: reads GPMF from .mp4 and **.360**, GoPro MAX listed | GPS for geotagging sampled frames |

## 5. Recommended pipeline (only flags confirmed in docs or source)

1. **Keep the original `.360`** (or `.LRV`/`.MP4`) as the telemetry source.
   - Check the tracks with `ffprobe` and look for the `gpmd` "GoPro MET" stream. It was stream 3 in the sample.
2. **Stitch to equirect** with GoPro Player (or max2sphere/the ffmpeg fork).
   - Assume the exported equirect has the **same frame timing as the `.360`** but no GPMF (**unverified**: confirm by comparing frame counts and duration).
3. **Extract frames with known PTS**, e.g. `ffmpeg -i in.mp4 -vsync 0 -start_number 0 frames/frame_%05d.jpg`. Read the PTS with `ffprobe -show_packets`.
4. **Parse the GPMF and build the per-frame trajectory** (`work/gpmf-test/build_traj.py` is a 100-line demo).
   - Timestamp GPS5 on the MP4 clock from the payload PTS, not GPSU.
   - Use GPSU only for absolute UTC. The demo's median GPSU−PTS offset is ≈ 43.49 s ± 0.05; drop the first payload.
   - Filter out samples with GPSF < 3 or GPSP > 500.
   - Interpolate to frame PTS, then convert with pyproj to ECEF (EPSG:4978) / local ENU, or to EPSG:2955 (+ CGVD2013 if needed).
5. **Feed COLMAP.** Pick one:
   - **(a) Training route (gsplat).** Write GPS EXIF into the equirect frames (exiftool), then run `python python/examples/panorama_sfm.py --input_image_path frames --output_path out` (optional `--matcher`, `--mapper`, `--pano_render_type`).
     - Renders inherit the GPS, so the DB gets WGS84 priors.
     - Then run `colmap model_aligner --input_path out/sparse/0 --output_path out/geo --database_path out/database.db --ref_is_gps 1 --alignment_type enu --alignment_max_error 3.0`.
     - Or use `ecef` so all sensors share one frame.
     - **Unverified end-to-end.** I tested the native-spherical path, not this exact command chain.
   - **(b) Native spherical, quick poses.** Run `colmap feature_extractor --database_path db --image_path frames --ImageReader.camera_model EQUIRECTANGULAR --ImageReader.single_camera 1`, then `colmap sequential_matcher --database_path db`.
     - Then either `colmap pose_prior_mapper --database_path db --image_path frames --output_path sparse --overwrite_priors_covariance 1 --prior_position_std_x 3 --prior_position_std_y 3 --prior_position_std_z 5 --use_robust_loss_on_prior_position 1`, or `mapper` followed by `model_aligner --ref_images_path ref_gps.txt --ref_is_gps 1 --alignment_type enu --alignment_max_error 3.0`.
     - `--ImageReader.camera_params "w,h"` may also be needed (the sample used `1408,704`). I tested this via pycolmap and not the CLI, so the CLI spelling of the model is **unverified**.
   - **(c) Direct priors.** pycolmap `PosePrior(position, position_covariance, coordinate_system=CARTESIAN)` written with `Database.write_pose_prior`, then mapping with `use_prior_position=True` (tested).
6. **Use one ENU origin for everything.** COLMAP's `enu` uses the first image as origin, so instead convert all GoPro and drone positions yourself to one fixed ENU origin (e.g. the flypath tileset origin) and use CARTESIAN priors or `--ref_is_gps 0`. Then the `build_3dtiles.sh` `--coordinate`/`--transform` ENU placement in PR #4 can reuse the same origin.

## 6. Proof run (`work/gpmf-test/`, public GoPro sample `max-360mode.mp4`, 12.1 s, 1408×704, 23.976 fps)

- **Telemetry.** All four parsers read the sample.
  - GPS5: 211 samples ≈ 17.5–18.0 Hz. GPSF = 3; GPSP 163–191.
  - CORI/IORI/GRAV at frame rate; MAGN ~25 Hz; ACCL ~198 Hz; GYRO ~789 Hz.
  - GPSU: 2019-11-18 23:44:42.590 UTC (15:44:42 PST, America/Vancouver).
  - The first payload's GPSU jumps 2.035 s to the next payload, so it's stale. Drop it.
- **Trajectory.** `build_traj.py` produced 291 per-frame positions (13.6 m walk) and wrote `ref_gps.txt` (model_aligner GPS format) and `ref_enu.txt` (metric ENU).
- **SfM.** pycolmap 4.2.1, CPU, every 3rd frame (97 images), `EQUIRECTANGULAR` camera, sequential matching. Features plus matching took 18 s.
  - **A: no priors, then `align_reconstruction_to_locations`** (RANSAC max_error 3 m): 97/97 registered in 140 s. Sim3 scale 1.146. Camera-centre-vs-GPS median 0.11 m, max 9.06 m.
  - **B: CARTESIAN ENU priors (σ 3/3/5 m), robust loss, `use_prior_position=True`:** 97/97 registered in 175 s, already in ENU with no extra alignment step. Median 0.10 m, 90th percentile 0.18 m. One outlier frame (`frame_00282`, 11.8 m, 80 points).
  - **Caveat on these residuals.** They measure consistency between the SfM shape and the GPS track, not absolute accuracy. With 13 m of travel, Sim3 rotation and scale are only weakly constrained.
- **What this proves:** spherical camera plus pose priors works end-to-end in 4.2.1, which the source review alone had left unverified.

## 7. Gotchas

- **GPMF only lives in the original files.** Windows GoPro Player exports drop it (mapillary_tools #747). GoPro community posts mention an "Retain GPMF Data" export option and an ffmpeg remux recipe (`-map 0:3 -c copy`). I saw both only as search snippets: **unverified**.
- **Use the MP4 clock, not the GPS clock.**
  - Sample rates aren't stored, and the clock is ±1% with jitter (gpmf-parser README).
  - The first GPS payload can be stale.
  - GPSU has only 1 Hz granularity.
  - GPS9 (HERO11+/MAX2) carries per-sample time; GPS5 doesn't.
- **DOP is not metres** (exiftool's label is misleading). Filter by fix and DOP; don't use DOP as σ.
- **Altitude datum varies:**
  - Older firmware is ellipsoidal.
  - GPSA=MSLV means MSL.
  - COLMAP EXIF and Cesium need ellipsoidal heights.
  - BC LiDAR is CGVD2013 (N ≈ −15.15 m at Kaslo, from pyproj).
- **Use 4.0+ for EXIF longitudes.** Before 4.0, the EXIF GPS longitude sign was wrong (fixed by #3935).
- **Don't mix WGS84 and CARTESIAN priors.** `ConvertPosePriorsToENU` throws.
- **COLMAP's ENU origin is the first image.** Fix your own origin for multi-sensor fusion.
- **No heading or rotation priors exist.** CORI is relative to capture start; only gravity is usable.
- **Antenna-to-lens offset.** The GNSS antenna is a few cm from the optical centre. That's negligible against consumer GPS error, so it isn't modelled (**unverified** magnitude).
- **gsplat needs perspective or fisheye cameras.** Don't feed it an EQUIRECTANGULAR model.
- **Caspar GPU BA** has no priors and no spherical support.
- **Python packaging:**
  - py-gpmf-parser and telemetry-parser wheels only go up to cp312, so use a Python 3.12 venv.
  - pygpmf-oz overwrites `gpmf` and breaks ffmpeg-python.
- **Masks.** Mask the operator and selfie-stick (`camera_mask_path`) for 360. In the sample the walker is visible.

## 8. Relevance to flypath and cesium-splat-dsm-viewer

- **flypath PR #4 (`build_3dtiles.sh`) needs an ENU origin and ellipsoidal height.** A GPS-registered COLMAP model in one fixed ENU frame (route 5c/6) gives the `--coordinate` origin and makes the PLY "already ENU-aligned", which was the open caveat.
- **Kaslo:**
  - GoPro street-level frames with GPS priors can be co-registered with the drone frames (DJI EXIF GPS is a second set of priors in the same CARTESIAN ENU).
  - Then check against the 1 m BC LiDAR DEM. Use ground points (road crown, curbs) from the sparse model vs the DEM, after converting CGVD2013 → ellipsoidal (N ≈ −15.15 m) and NAD83(CSRS) vs WGS84.
  - The NAD83(CSRS)–WGS84 offset (~1–2 m) is **unverified**, and it matters at LiDAR scale.
- **Expect GoPro GPS alone to place the model within metres.** Use LiDAR or ground control as the final vertical and horizontal reference, e.g. a model_aligner `custom` alignment to DEM-derived points, or ICP against the DEM.

## 9. Practical next steps

1. On a real Kaslo `.360` clip:
   - run `ffprobe` to find the gpmd stream;
   - check GPSA and firmware;
   - run `build_traj.py`, passing the stream index.
2. Verify that the equirect export frame count equals the `.360` frame count. If not, map times by PTS.
3. Run `panorama_sfm.py` (PERSPECTIVE_OVERLAPPING) with GPS-EXIF frames, then model_aligner with a shared ENU origin, and train gsplat on `out/sparse`.
4. Add DJI frames' EXIF GPS as CARTESIAN priors in the same ENU frame. Confirm whether the Mini 5 Pro offers RTK.
5. Compare sparse ground points with the BC LiDAR DEM to quantify the residual offset before tiling.

## References (all opened this session)

- COLMAP changelog: https://colmap.github.io/changelog.html
- COLMAP source/docs, main @ 3db6eb0: https://github.com/colmap/colmap. Files read:
  - `doc/faq.rst` (pose priors, geo-registration), `doc/rigs.rst`, `doc/cli.rst`
  - `src/colmap/sensor/models/spherical.h`, `geometry/pose_prior.h`, `exe/sfm.cc`, `exe/model.cc`
  - `python/pycolmap/panorama.py`
- pycolmap 4.2.1: https://pypi.org/project/pycolmap/
- gsplat (main, 2026-09-19): https://github.com/nerfstudio-project/gsplat (`gsplat/rendering.py`, `examples/datasets/colmap.py`)
- nerfstudio: https://github.com/nerfstudio-project/nerfstudio (`process_data/equirect_utils.py`, `colmap_converter_to_nerfstudio_dataset.py`)
- SphereSfM: https://github.com/json87/SphereSfM
- GLOMAP (archived): https://github.com/colmap/glomap
- GoPro gpmf-parser README and samples: https://github.com/gopro/gpmf-parser
- gpmf-parser issue #81 (GPSA/WGS84): https://github.com/gopro/gpmf-parser/issues/81
- gopro-telemetry: https://github.com/JuanIrache/gopro-telemetry · https://www.npmjs.com/package/gopro-telemetry
- telemetry-parser: https://github.com/AdrianEddy/telemetry-parser
- py-gpmf-parser: https://github.com/urbste/py-gpmf-parser
- pygpmf-oz: https://pypi.org/project/pygpmf-oz/
- gpmf: https://pypi.org/project/gpmf/
- gopro2gpx: https://github.com/juanmcasillas/gopro2gpx
- gopro-overlay: https://github.com/time4tea/gopro-dashboard-overlay
- exiftool: https://exiftool.org/
- mapillary_tools and issue #747: https://github.com/mapillary/mapillary_tools · https://github.com/mapillary/mapillary_tools/issues/747
- trek-view max2sphere: https://github.com/trek-view/max2sphere
- Papers:
  - Jiang S., You K., Chen W., Weng D., Li Y. (2024). 3D reconstruction of spherical images based on incremental structure from motion. *Int. J. Remote Sensing* 45(8). https://doi.org/10.1080/01431161.2024.2334810
  - Jiang S., You K., Li Y., Weng D., Chen W. (2024). 3D reconstruction of spherical images: a review. *Geo-spatial Information Science* (CC-BY). https://doi.org/10.1080/10095020.2024.2313328
  - Pan L., Baráth D., Pollefeys M., Schönberger J.L. (2024). Global Structure-from-Motion Revisited. ECCV 2024. https://doi.org/10.1007/978-3-031-73661-2_4 · https://arxiv.org/abs/2407.20219
  - You K., Jiang S., et al. (2026). Graph-order scheduling and cascade hashing for fast feature matching of spherical images. *ISPRS JPRS* 231. https://doi.org/10.1016/j.isprsjprs.2025.10.025
