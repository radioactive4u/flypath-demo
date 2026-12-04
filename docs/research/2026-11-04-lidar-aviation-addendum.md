# Addendum to the 2026-11-02 LiDAR + Aviation + 3DGS Digest (2026-11-04)

**For:** Lucas Crawford / Terrably Runed (Mini 5 Pro, LidarBC 1 m DEM, COLMAP + gsplat, Kaslo, GoPro Max 360, CesiumJS 3D Tiles, itsthesheet.ca change detection)
**Window:** 2026-11-02 to 2026-11-04. **Dedup:** checked against `2026-11-02-lidar-aviation-digest.md` (and its tools section) and `papers.csv`.
**Generated:** Wed 2026-11-04 ~09:00 MST (America/Edmonton). UTC times are converted.

**Bottom line:** There are no new peer-reviewed papers or arXiv preprints from Nov 3–4 that matter for the stack. What's new is (a) write-ups of our own work from Nov 3 that aren't in flypath yet, and (b) four tool releases from Nov 2–3. Every release date below was read from the GitHub Releases API or PyPI on 2026-11-04.

---

## Part 1: Our own work since Nov 2, not yet in flypath `docs/research/`

### 1. GoPro Max GPMF telemetry → georeferenced COLMAP → gsplat
**Project:** internal research note, 2026-11-03 (`2026-11-03-gopro-max-gpmf-colmap-georef.md`, proof run in `work/gpmf-test/`).
**Summary:** COLMAP 4.1.0+ has a native `EQUIRECTANGULAR` camera (4.2.1 is the latest). It takes GPS through `pose_prior_mapper` priors or `model_aligner --ref_is_gps`, but it can't read GPMF, so you extract the telemetry yourself (best tool: `telemetry-parser`; cross-check with `exiftool -ee`). On a public GoPro Max 360 clip, pycolmap 4.2.1 registered all 97 of 97 frames with ENU pose priors. The median camera-to-GPS residual was 0.10 m, but that measures internal consistency, not absolute accuracy.
**Why it matters:** This lets GoPro 360 ground captures land in the same ENU/ECEF frame as Mini 5 Pro flights and the LidarBC DEM, so they can be fused in Cesium.
**Link/DOI:** internal; no DOI. Sources (COLMAP changelog, gsplat parser, mapillary_tools #747) are listed in that file.
**Implementation note:** gsplat rejects spherical cameras, so train from the `panorama_sfm.py` perspective rig, which copies the GPS EXIF to each view. Use heights from the original `.360`/`.MP4` (exports drop GPMF), with h = H + N (N ≈ −15.15 m at Kaslo) if GPSA = MSLV. **Unverified:** the exact `panorama_sfm.py` → `model_aligner` CLI chain, Max GNSS accuracy, and CORI/GRAV axis conventions.

### 2. Splat epoch change detection for construction progress (itsthesheet.ca)
**Project:** internal research note, 2026-11-03 (`2026-11-03-splat-epoch-change-detection.md`, about 40 cited papers).
**Summary:** Naive splat-to-splat nearest-neighbour differencing doesn't work. GS-Diff (2026) measured 0.110 mIoU naive against 0.644 with drift and observability modelling. The most metric and mature route is geometric splats (2DGS/GOF/PGSR) → DSM/points → DoD and M3C2 (py4dgeo), with semantic labels (SAM2/DINO) as an optional extra.
**Why it matters:** This gives cut/fill volumes and percent-complete numbers against the 1 m LidarBC DEM and the previous epoch. The main error source is registration, not the choice of method.
**Link/DOI:** internal; no DOI. Per-paper DOIs are in that file and in `papers.csv`.
**Implementation note:** Run one geometric 3DGS per epoch in a shared ENU frame with gsplat `app_opt`/`bilateral_grid` on. Then ICP on a stable-terrain mask, and use the residual RMSE as the level of detection. Planet SkySat tasking drops from about November to February at this latitude, so expect a winter gap. **Unverified:** GS-Pool code release status and several venues (flagged in that file).

### 3. Gaussian-Splat-Lite + 3D Tiles: tested both viewers (flypath PR #4)
**Project:** test notes, 2026-11-03 (`work/3dtiles-test/notes.md`); an earlier viewer check (not part of this snapshot).
**Summary:** `gaussian-splat-lite@1.6.2` itself has no 3D Tiles code. Tileset support comes from `3d-tiles-rendererjs-3dgs-plugin@0.3.1` (reader, with `3d-tiles-renderer@0.5.4`) and `3dgs-ply-3dtiles-converter@0.6.5` (writer, `--coordinate "[lat,lon,h]"`). The same placed tileset loaded in GSL (WebGL2) and in CesiumJS 1.147.0. The root transform is an ellipsoidal coordinate you pass in; this note does not record a site.
**Why it matters:** One tileset can serve both the flypath viewer and cesium-splat-dsm-viewer, alongside the LidarBC terrain.
**Link/DOI:** npm packages above; no DOI.
**Implementation note:** Cesium (1.135 or newer) routes GLB to splats **only** when the tileset requires both `KHR_gaussian_splatting` and `KHR_gaussian_splatting_compression_spz_2`, so keep the converter's SPZ output. A tileset without a root transform sits at Earth's centre. WebGPU is **untested** (no GPU on the VM), so it needs a check on real hardware. `build_rad.sh` is still pinned to GSL 1.6.1.

---

## Part 2: Releases Nov 2–4, 2026 (new finds)

### 4. CesiumJS 1.147
**Project:** CesiumGS/cesium 1.147, released 2026-11-02 19:09 UTC (12:09 MST). It isn't in the 11-02 digest.
**Summary:** This is the monthly release that the PR #4 test ran against (npm 1.147.0). Its CHANGES.md continues the Gaussian-splat fixes from 1.140 onward: modelMatrix/SH frame, the >16M-splat crash, and SPZ decode speed. I read those from the CHANGES.md history in the package, not a 1.147-specific note.
**Why it matters:** It's the tested baseline for splat 3D Tiles over LidarBC terrain in cesium-splat-dsm-viewer.
**Link/DOI:** https://github.com/CesiumGS/cesium/releases/tag/1.147; no DOI.
**Implementation note:** Pin `cesium@1.147.0` in cesium-splat-dsm-viewer to match PR #4. Cesium still marks splat support `@experimental`.

### 5. 3DTilesRendererJS v0.5.4
**Project:** NASA-AMMOS/3DTilesRendererJS v0.5.4, released 2026-11-03 08:03 UTC (01:03 MST).
**Summary:** The release adds Babylon.js/PlayCanvas tile-fade support, a `maxPointSize` cap for point clouds, and JSON implicit subtrees. It also fixes additive tilesets with external/implicit content that rendered nothing, and Potree 1.8 loading.
**Why it matters:** It's the base renderer under the GSL 3D Tiles plugin. It was already used in the Nov 3 test, so PR #4 is current. The point-cloud fixes also help if LidarBC LAZ is streamed as 3D Tiles or Potree.
**Link/DOI:** https://github.com/NASA-AMMOS/3DTilesRendererJS/releases/tag/v0.5.4; no DOI.
**Implementation note:** No action is needed beyond keeping `3d-tiles-renderer@0.5.4` pinned. If you use ADD-refine tilesets with external children (for example, splat tiles plus LiDAR), this version fixes the empty-render bug.

### 6. LibreYOLO 1.7.x with Speridlabs Idol (image → splat)
**Project:** LibreYOLO v1.7.0 (2026-10-31 22:25 UTC), v1.7.1 (2026-11-01), **v1.7.2 (2026-11-03 18:15 UTC, 11:15 MST)**. The repo is MIT; the release notes say Idol's code and weights are Apache-2.0.
**Summary:** `LibreGen("speridlabs-idol")("chair.jpg").save("chair.ply")` turns one photo of an object into a whole-object 3DGS `.ply`/`.splat`. v1.7.2 is a packaging fix so that `pip install "libreyolo[all]"` works on Python 3.12/3.13 and ARM (Paddle moves to its own extra).
**Why it matters:** It's of little use for metric terrain or site reconstruction, since it produces single objects with no georeference or metric scale. It could be a placeholder-asset generator (for example, a site trailer or machinery) in Cesium scenes.
**Link/DOI:** https://github.com/LibreYOLO/libreyolo/releases/tag/v1.7.2 ; https://speridlabs.com/research/idol ; no DOI.
**Implementation note:** If you try it, use v1.7.2. **Unverified:** the "<8 GB GPU" requirement (from the X post; I didn't confirm it in the release notes).

### 7. py4dgeo v1.2.1
**Project:** 3dgeo-heidelberg/py4dgeo v1.2.1, released 2026-10-29 14:28 UTC. It's inside the 11-02 window but the digest missed it, so it's included as a catch-up.
**Summary:** This is a patch release of the M3C2 / 4D point-cloud change library recommended in item 2.
**Why it matters:** It's the core tool for per-epoch M3C2 with a level of detection at Kaslo.
**Link/DOI:** https://github.com/3dgeo-heidelberg/py4dgeo/releases/tag/v1.2.1; no DOI for the release.
**Implementation note:** Pin `py4dgeo==1.2.1` in the change-detection prototype. **Unverified:** I didn't read the patch's contents.

### Context, not new: XGRIDS LCC2
I verified the public LCC2 spec: https://github.com/xgrids/LCC2Whitepaper. It's an LOD N-ary tree with PLY/SPZ/SOG splat storage and optional mesh/BVH. Its last commits are dated 2026-06-02 to 06-16 ("remove beta"). LCC Studio's converter exports LCC/LCC2 to 3D Tiles (and 3TZ). **Nothing about LCC2 was released Nov 3–4.** What the @lyzzz97 X post concerns is GSL's LCC2 streaming support. I didn't re-open the post itself today.

**Checked and found nothing new since Nov 2:** PDAL (latest 2.10.2, June 2026), laspy (2.7.0, Jan 2026), Open3D (v0.20.0, Sep 2026), gsplat (last tag v1.5.3, Jul 2025), COLMAP (4.2.1, Sep 2026). arXiv API (abstracts searched for 3DGS+LiDAR, 3DGS+UAV/aerial, UAV terrain path planning, LiDAR change detection; submitted since Nov 2): one hit, *MiCaDe: Online LiDAR-Camera Miscalibration Change Detection for Autonomous Driving* (Sgaravatti et al., arXiv 2611.04912, 2026-11-03). I excluded it because it's about car sensor extrinsics, not relevant. Not added to papers.csv.

---

## Practical next steps for flypath
1. **Decide on PR #4** (3D Tiles path). It's current with Cesium 1.147.0 and 3d-tiles-renderer 0.5.4. While there, bump `build_rad.sh` from GSL 1.6.1 to 1.6.2.
2. **Add the Nov 3 notes to `docs/research/`** (docs-only PR): `2026-11-03-gopro-max-gpmf-colmap-georef.md`, `2026-11-03-splat-epoch-change-detection.md`, this addendum, and README index lines.
3. **Run one real GoPro Max `.360` clip from Kaslo** through `telemetry-parser` → `panorama_sfm.py` (perspective) → `model_aligner --ref_is_gps 1 --alignment_type enu`. Then check the result against LidarBC DEM ground heights, using ellipsoidal heights.
4. **Test WebGPU on your laptop GPU** with the PR #4 tileset (the VM couldn't).
5. **Prototype epoch-0 change detection** from the October Mini 5 Pro flight: 2DGS → 10 cm DSM → DoD against the LidarBC 1 m DEM, and py4dgeo 1.2.1 M3C2. Record the ICP residual as the level of detection.

## Unverified
- Max GNSS accuracy, firmware height datum, and the CORI/GRAV axis order (item 1).
- The full panorama → model_aligner CLI chain (item 1).
- WebGPU rendering of the GSL tileset (item 3).
- Idol's GPU memory figure (item 6).
- py4dgeo 1.2.1 patch contents (item 7).
- The NAD83(CSRS)–WGS84 offset (~1–2 m) in BC.
