# LiDAR + Aviation + Gaussian Splatting Digest: 2026-11-16

**For:** Lucas Crawford / Terrably Runed (LidarBC ~1 m DEM flight-planning apps; DJI Mini 5 Pro, no RTK; Kaslo, BC; multi-epoch COLMAP + gsplat construction monitoring; CesiumJS 1.147 viewer in flypath; itsthesheet.ca)
**Coverage window:** 2026-11-09 to 2026-11-16. One item (PLS-GS) was first submitted to arXiv on 2026-11-07 05:33 MST but only announced in the Tue Nov 10 listing, so the 11-09 sweep missed it; it is flagged. The Drones paper (item 1) carries a publication date of 2026-11-06, but its DOI was registered 2026-11-09 and it is in no earlier file.
**Generated:** Mon 2026-11-16 ~09:30 MST (UTC-7). All times below are converted from UTC to MST.
**Dedup:** checked against every earlier file in this folder (all `*.md` digests/addenda/notes/briefs, `README.md`, `papers.csv`, `pulls-2026-11-09.md`, `kaslo-proof-case/*.md`, `requests/2026-11-11-direction-review/README.md` and `paywalled_queue.csv`, plus PDF filenames in `requests/`). Matched by DOI (195 seen), arXiv ID (118 seen), repo and title. None of the 7 ranked items appear in those files. Shared items that did appear earlier are marked **follow-up**.

**Overall ranking (practical relevance):** 1st #4 3DGS-Matcher · 2nd #5 PLS-GS · 3rd #1 terrain-aware noise mapping · 4th #6 GeoPilot (shared intrinsics) · 5th #7 CityGS-MVS · 6th #2 voxel airspace updates · 7th #3 terrain-aware multi-drone search. LiDAR/aviation research was thin this week; the most useful aviation item is a tool change (PX4 SIH terrain from a GeoTIFF DEM, tools section).

## How this was checked
- **Discovery:**
  - arXiv API (`export.arxiv.org`, `submittedDate:[202611090000 TO 202611162359]`, 7 topic queries; 139 hits, most from the broad ALS/point-cloud query were off-topic), plus the full `/list/{cs.RO,cs.CV,eess.SY,cs.GR,eess.IV,physics.geo-ph}/pastweek` listings (1,573 unique entries; announcement days Mon Nov 9, Tue 10, Wed 11, Fri 13, Mon 16 — no Thu Nov 12 block appeared on the pastweek pages), keyword-filtered to 161 new titles
  - Crossref (`from-created-date:2026-11-09,until-created-date:2026-11-16`, 22 topic queries)
  - OpenAlex for abstracts where Crossref had none (it worked this week)
  - GitHub Releases / merged-PR search, PyPI JSON and CRAN for tools; CesiumJS `CHANGES.md` on `main` (last commit 2026-11-16 06:00 MST)
  - Web search for LidarBC news and for World Labs Atlas
- **DOIs and URLs:** every DOI below was resolved with `curl https://doi.org/<doi>` and returned HTTP 302 to the publisher or arXiv (`work/scan-1116/doi_check.txt`). Every arXiv, GitHub, project-page, MDPI PDF and vendor URL returned HTTP 200 on 2026-11-16 (`work/scan-1116/url_check.txt`).
- **Numbers:** every number is quoted from the full text, the abstract, or the repo README/PR/release named beside it. Where I only had the abstract, I say so. I have not added or tuned any setting myself.
- **Gaps:** IEEE Xplore, Wiley, Springer and J-STAGE full texts weren't reachable by script (Wiley returned a Cloudflare challenge; J-STAGE is subscription-only for item JSPRS 65:285). The Applied Geomatics review's abstract is elided by the publisher in Crossref, OpenAlex and Semantic Scholar, so I have only its title. Journal items from Nov 13–16 are probably under-indexed in Crossref.
- **Working files:** raw results, PDFs and text extracts are in `work/scan-1116/` (new folder; nothing existing was touched).

---

## Top 3 for full-text pull
1. **Yan, Wei, Zhu & Zhang 2026, "Ground control and image geometry for reliable UAV photogrammetric terrain modelling: a critical review", *Applied Geomatics* 18(4):179 (Springer).** https://doi.org/10.1007/s12518-026-00836-6
   - Closed access (OpenAlex `oa_status: closed`); abstract elided everywhere, so **I have read nothing beyond the title**. Published 2026-11-16 (DOI registered 2026-11-15 17:39 MST).
   - Pull it for whatever it says on GCP count/distribution versus image geometry (obliques, convergent views, GNSS-only blocks). That is the exact trade-off for Kaslo with no RTK and LidarBC-anchored georeferencing.
2. **Yoshida, Nagao & Mori 2026, "3D Gaussian Splatting Reconstruction from Oblique Photographs and Detection of Ground Surface Changes Using Airborne LiDAR Surveying", *J. Japan Society of Photogrammetry and Remote Sensing* 65(5):285–288.** https://doi.org/10.4287/jsprs.65.285
   - J-STAGE "Journal restricted access"; author names are listed "[in Japanese]", so the body is probably Japanese. Released 2026-11-10.
   - Abstract (J-STAGE): a 3DGS model built from oblique aerial photos after the 2026 Kumamoto Earthquake was distributed via the web, and surface deformation in Yatsushiro City and Hikawa Town was quantified from pre/post airborne LiDAR. Pull it for the splat web-delivery stack and the LiDAR-differencing thresholds. UBC may not hold this journal.
3. **Zhao, Deng, Wan, Meng, Zhang, Yang & Yuan 2026, "CityGS-MVS: Large-scale 3D Reconstruction with Multi-View Guided Gaussian Splatting", *IEEE TGRS* (early access).** https://doi.org/10.1109/TGRS.2026.3751704
   - OpenAlex marks it hybrid OA, but IEEE blocks scripted access, so I read only the abstract. Pull it for the DR-MVS depth-range narrowing and the GauU/Mill-19 geometry tables (item 7).
   - Alternate: Albardaner et al. 2026, IEEE RA-L, https://doi.org/10.1109/LRA.2026.3753879 (item 4) — for the aerial-ground results table, which the README doesn't reproduce.

---

## Section A: LiDAR / DEM flight planning and terrain

### 1. Terrain-Aware Noise Mapping Framework for Low-Altitude Aircraft Operations Using Terrain-Based Receiver Grids
**Authors and year:** Shiho Lee, Dahui Choi, Sangho Kim (Konkuk University), 2026.
**Venue:** *Drones* 10(11):834 (MDPI), CC BY 4.0. Published 2026-11-06; DOI registered 2026-11-09 10:25 MST.
**Link and DOI:**
- DOI: https://doi.org/10.3390/drones10110834
- OA PDF: https://mdpi-res.com/d_attachment/drones/drones-10-00834/article_deploy/drones-10-00834.pdf (read in full)

**Summary:** The framework converts time-stamped UAV/UAM trajectories (here PX4 v1.16.2 SITL ULog flights of an X500) into operating-state-dependent source levels, propagates sound to a terrain-following receiver grid (receiver z = DEM elevation + 1.5 m) with simplified ISO 9613-2 terms including terrain screening, and integrates SEL and Lden maps. Against FAA AEDT on the Ulsan scenario (1:5000 NGII terrain, 560 m MSL) it gave SEL bias +0.16 dB, MAE 1.86 dB, RMSE 3.15 dB, with ~92.5 % of receivers within ±5 dB but local maxima of 17.42 dB (Table 18).

**Key numbers (full text):**
- Receiver-grid sensitivity: on smooth cases T1/T2 RMSE reached 0.21 dB at 100 m spacing; terrain cases with diffraction (T3/T4) had "substantially larger" errors at the same spacing.
- Per-frame compute (single Python process, Table 11): ~15.4 s at 10 m spacing, ~2.6 s at 25 m, ~0.69 s at 50 m, ~0.20 s at 100 m; peak memory 192.324 MiB for T1 at 10 m.
- Frame interval had a "comparatively limited" effect, but the authors note that at 20 m/s going from 1 s to 4 s frames moves the source 20 → 80 m between frames.
- Data: available on request; no code.

**Why it matters for BC LiDAR flight-planning apps:**
- It's a published recipe for a "neighbour noise exposure" layer driven by exactly what flypath already has: a planned trajectory plus a DEM. Kaslo is residential and lakeside, so a noise footprint per flight plan is a credible add-on for permits and neighbour relations.
- The finding that grid resolution matters most near terrain-screening edges argues for adaptive (finer near ridges) receiver grids on Kootenay slopes.

**Implementation note:**
- Prototype: resample the LidarBC 1 m DEM to a 25–50 m receiver grid (finer near breaks of slope from the existing slope raster), step the flypath trajectory at 1 s, and use the paper's broadband geometric-divergence + atmospheric absorption terms (α = 2.30 dB/km at 500 Hz per ISO 9613-1, as they used) with a DEM line-of-sight screening test.
- Source levels come from X500 flight tests (passes analysed at 10 m AGL, 10 m/s); Mini 5 Pro levels would have to be measured. Present the output as scenario exceedance, not validated impact — the authors say the same.

### 2. Efficient Voxel-Based Updating of Changing Low-Altitude Conditions for Prismatic Airspace Topologies
**Authors and year:** Yamin Zhang, Rong Xu, Bin Hu, Kaiyu Nie, Hang Zhao, Bo Chen, Qinglei Kong, 2026.
**Venue:** *Aerospace* 13(11):1050 (MDPI), CC BY 4.0. Published 2026-11-10.
**Link and DOI:**
- DOI: https://doi.org/10.3390/aerospace13111050
- OA PDF: https://mdpi-res.com/d_attachment/aerospace/aerospace-13-01050/article_deploy/aerospace-13-01050.pdf (read in full)

**Summary:** The EB (Edge-Begin/Edge-End) algorithm scans prismatic restricted volumes (e.g., temporary flight restrictions) into gap-free sets of hierarchical 3D Morton-coded voxels, so an airspace grid can be updated quickly when restrictions change. Per the abstract, at province scale it took 11.67 s versus >35,000 s for baselines and 39.73 MB versus 838.97 MB peak memory, with a 0 % missed-voxel rate.

**Why it matters for BC LiDAR flight-planning apps:**
- flypath needs to mask NAV CANADA restricted areas, aerodrome zones and NOTAM-style temporary restrictions against DEM-relative flight lines. Rasterising those prisms into a 3D voxel index is a clean way to do fast "does this segment enter restricted airspace at this altitude" queries.

**Implementation note:**
- The scanline idea is simple enough to reimplement from the paper's pseudo-code (data "contained within the article"; no code). Pair it with the drone-tm no-fly-zone omission logic noted in the 11-09 digest.
- Their altitude reference is absolute; for flypath, store voxel z in both MSL and DEM-relative AGL so the 122 m AGL limit can be checked against LidarBC terrain.

### 3. Terrain-Aware Thompson Sampling for Multi-Drone Search and Rescue
**Authors and year:** Riana Gagnon Souleiman, Giovanni Beltrame, 2026.
**Venue:** arXiv preprint, v1 2026-11-10 12:45 MST; accepted to DARS 2026 (per the paper).
**Link and DOI:** https://arxiv.org/abs/2611.14685 (DOI 10.48550/arXiv.2611.14685)

**Summary:** A decentralised multi-drone Thompson-sampling search uses a terrain-informed prior (elevation, watershed, track-offset, displacement-ring and dispersion-angle SAR models) on 30 m × 30 m cells — the footprint of a drone at 80 m with a 21° camera FOV — and discounts detections by fractional forest cover. On YOSAR cases with 5–20 agents at 50 km/h it reached ~87 % success within 60–247 s on 1.5 km² and ~75–91 % within 161–466 s on 3.8 km² (abstract).

**Why it matters for BC LiDAR flight-planning apps:**
- It's a worked example of turning DEM-derived terrain layers plus a canopy-occlusion term into an area-coverage priority map — the same pattern as LidarBC DEM + CHM → "where is the ground actually visible from the air" weighting for capture planning.

**Implementation note:**
- Low priority for Kaslo. The reusable piece is the fractional-forest-cover detection discount: compute it from the LidarBC canopy height model per footprint cell and use it to down-weight coverage credit for nadir images over dense canopy. No code link found.

---

## Section B: 3DGS / capture / SfM (4 items)

### 4. 3DGS-Matcher: Revisiting Color-Centric Registration for 3D Gaussian Splats (+ MIT code)
**Authors and year:** J. Albardaner, F. Auger, F. Lanthier, A. Santamaria-Navarro, 2026.
**Venue:** *IEEE Robotics and Automation Letters* (early access, pp. 1–8). DOI registered 2026-11-13 13:12 MST.
**Link and DOI:**
- DOI: https://doi.org/10.1109/LRA.2026.3753879 (resolves to https://ieeexplore.ieee.org/document/11794152/)
- Code: https://github.com/JaumeAlbardaner/3DGS-Matcher (C++/CMake + Python packaging; MIT licence file; repo created 2026-10-29, last push 2026-11-05)
- Project page / dataset: https://jaumealbardaner.github.io/3DGS-Matcher/

**Summary:** Because splat shapes are optimised for rendering (the README reports 84 % of primitives across 121 maps have anisotropy > 0.95), the method registers two splat maps using per-primitive colour and opacity: KISS-Matcher-style coarse alignment with a 37-D descriptor (RGB, opacity and "ColorPFH", a CIELAB colour-difference histogram), then a colour-weighted GICP refinement, all CPU-only. At a 0.5 m / 5° success threshold, colour-aware keypoints raised coarse success from 45 % to 80 % and colour-weighted refinement reached 85 %, versus 6 % for a geometry-only baseline (abstract); it was demonstrated on a real drone-to-ground farmhouse pair.

**Why it matters for BC LiDAR flight-planning apps:**
- This is the missing "epoch N splat → reference splat" rigid alignment step for Kaslo, working directly on gsplat PLY output without re-rendering.
- Their real dataset (TRIFFID) used a **DJI Mini 2** with GNSS-tagged 4K video and includes "a farmhouse recorded at different construction stages" — very close to the Kaslo use case. Dataset download on CORA is "coming soon".

**Implementation note:**
- `./build/align_two_splats source.ply target.ply` prints `T_target_source`. Published defaults: `--voxel-size 0.5` m, `--cpfh-radius 1.0` m, `--voxel-ab 5`, `--refine color-gicp`.
- **Both inputs must already be metric** (SE(3) only, no scale). So: georeference each epoch first (LidarBC anchors / COLMAP `model_aligner`), then use 3DGS-Matcher as the fine epoch-to-reference step, and keep ICP on stable ground as a cross-check.
- README warning: drone reconstructions accumulate near-transparent floaters that "swamp keypoint selection", and unfiltered clouds "can fail to match at every voxel size". Raise `--min-alpha` above its 0.0 default on real captures; the README gives no recommended value, so sweep it on a Kaslo pair.
- Mask out the construction footprint before registering, or changed geometry will bias the transform. Colour is lighting-sensitive; Kaslo epochs flown at different sun angles need testing.

### 5. PLS-GS: Probabilistic Lidar Scaffolds for Compact, Surface-Aligned Gaussian Splatting
**Authors and year:** Krishnan Harikumar, Alejandro Fontan, Thierry Peynot, Emili Hernández, Niko Sünderhauf (QUT Centre for Robotics; Emesent), 2026.
**Venue:** arXiv preprint, v1 2026-11-07 05:33 MST (announced Nov 10; **slightly older, new to us**). Accepted to WACV 2027 (per the paper).
**Link and DOI:**
- arXiv: https://arxiv.org/abs/2611.10699 (DOI 10.48550/arXiv.2611.10699)
- Code: https://github.com/k-harikumar/PLS-GS — README says "Code release is in preparation and coming soon"; currently README + teaser only, no licence file.

**Summary:** PLS-GS fits a hierarchical Gaussian mixture jointly over LiDAR position and colour, uses each component as a Scaffold-GS anchor whose covariance defines a local surface frame, and adds a Mahalanobis support loss that keeps rendering Gaussians near the LiDAR surface. On five GauU-Scene V2 aerial scenes (0.8–1.56 km², 27–94 M LiDAR points, 424–1215 images, 800 px), mean precision rose from 0.330 (Scaffold-GS initialised from the same LiDAR) to 0.484, Chamfer fell from 0.820 to 0.703 m, with 42 % of the storage and 1.7× the frame rate (Table 1).

**Key numbers (Table 1, means over 5 scenes):**

| Method | PSNR | Precision | Chamfer (m) | FPS | Train | Size |
|---|---|---|---|---|---|---|
| Scaffold-GS (SfM init) | 27.10 | 0.312 | 0.899 | 114.0 | 25:47 | 432.5 MB |
| Scaffold-GS (LiDAR init) | 26.48 | 0.330 | 0.820 | 114.4 | 25:09 | 413.2 MB |
| PLS-GS | 25.45 | 0.484 | 0.703 | 190.4 | 17:45 | 172.9 MB |

- **Trade-off:** PLS-GS loses ~1.0–1.65 dB mean PSNR versus the baselines. The ablation says LiDAR initialisation alone costs 1.0 dB "as the aerial LiDAR does not cover everything the cameras observe".

**Why it matters for BC LiDAR flight-planning apps:**
- It's the clearest recent evidence for "anchor the splat to measured LiDAR geometry" on aerial-scale scenes: smaller, faster, and geometrically closer splats — useful when the splat is used for measurement or differencing rather than pretty pictures.
- Caveat for Kaslo: GauU-Scene V2's LiDAR is "dense survey-grade" and already registered to the COLMAP frame (per the paper). LidarBC is a different epoch and density and must first be registered to each epoch, so it would mainly constrain bare ground and stable structures.

**Implementation note:**
- Wait for code. Meanwhile, the cheap test in gsplat is LiDAR-initialised Gaussians on masked stable ground (already on the 11-11 optional list).
- Their geometry is evaluated at thresholds τ ≈ 0.31–0.34 m with a mean Chamfer of 0.703 m — decimetre-to-metre level, not the cm-level change detection you want; keep geometric diffs on DEM/point clouds as the truth.

### 6. GeoPilot: Diagnosis-Guided Interventions and Geometric Evaluation for Aerial Reconstruction
**Authors and year:** Pengyu Yin, Jie Pan, Junxiang Tan, Mengqi Fu, Kun Cheng, Yifan Liu, 2026.
**Venue:** arXiv preprint, v1 2026-11-08 18:41 MST. No code link found.
**Link and DOI:** https://arxiv.org/abs/2611.11751 (DOI 10.48550/arXiv.2611.11751)

**Summary:** An LLM proposes reconstruction changes (programs or camera configurations), COLMAP/pycolmap + OpenMVS 2.4.0 execute them, and an external evaluator scores the mesh against LiDAR references (Dataset-1: 105,922,149 full LiDAR points). The main case: on 224 aerial images (7952 × 5304 px), **sharing one intrinsic model instead of per-image intrinsics improved all six geometric measures and reduced mean surface-to-reference distance by 7.04 %** (surface L1 down 0.139983 m to 1.8497 m; RMSE down 5.48 %), even though mean reprojection error rose from 1.400 to 1.523 px.

**Why it matters for BC LiDAR flight-planning apps:**
- Direct, quantified support for a capture/processing default: one camera, one shared intrinsic model per Mini 5 Pro flight (COLMAP `ImageReader.single_camera=1`), especially if you fix focus/zoom.
- It also shows lower reprojection error is not the same as better geometry — evaluate against LidarBC, not against COLMAP's own residuals.

**Implementation note:**
- Make `single_camera` the default in the flypath/itsthesheet COLMAP step and log reprojection error *and* a LidarBC stable-ground distance per run.
- Caveats from the authors: one reconstruction per configuration ("conditional evidence"), and reference-assisted alignment reversed the mean-distance ranking, so the gain applies to native-frame delivery. The LLM loop itself isn't needed.

### 7. CityGS-MVS: Large-scale 3D Reconstruction with Multi-View Guided Gaussian Splatting
**Authors and year:** Qi Zhao, Yangyan Deng, Jiaxu Wan, Yuqian Meng, Hong Zhang, Yifan Yang, Ding Yuan, 2026.
**Venue:** *IEEE Transactions on Geoscience and Remote Sensing* (early access). DOI registered 2026-11-10 13:02 MST. **Abstract only read.**
**Link and DOI:** https://doi.org/10.1109/TGRS.2026.3751704 (resolves to https://ieeexplore.ieee.org/document/11783120/)

**Summary:** A bidirectional loop couples 3DGS and multi-view stereo for large aerial scenes: the current Gaussians narrow the MVS depth-search range (DR-MVS), and the refined MVS depth then constrains the Gaussians to suppress floaters (DAGR). The authors argue MVS depth is scale-consistent without the affine alignment monocular depth needs, and report "superior geometric performance" on Mill-19, MatrixCity and GauU (abstract; no numbers in the abstract).

**Why it matters for BC LiDAR flight-planning apps:**
- Aerial, large-depth-range, limited-viewpoint capture is exactly the Mini 5 Pro grid case; MVS-depth supervision is an alternative to monocular-depth priors for cleaner splat geometry over terrain.

**Implementation note:**
- No code found (GitHub search, 2026-11-16). Until a repo appears, the practical equivalent is gsplat depth supervision from COLMAP/OpenMVS depth maps on the same images. Pull the PDF (top 3) before investing.

### Also noted (lower priority; abstracts read)
- **HLoD: Screen-Space Hierarchical Level-of-Detail Traversal for 3DGS.** J. U. Müller, J. Sommer, R. Klein. *Computer Graphics Forum* e70636, CC BY 4.0, 2026-11-13. https://doi.org/10.1111/cgf.70636 — one jointly trained parent-child hierarchy with GPU traversal by pixel-projection threshold, for continuous LoD and memory scaling. Relevant to splat tiles in Cesium; no numbers in the abstract, no code found.
- **FastWild-GS.** D. Ryu, S. Kim, M. Lee. arXiv 2611.13808 (2026-11-10 02:39 MST). https://arxiv.org/abs/2611.13808 — per-image appearance token + 6-parameter colour transform; 8.8 min/scene on PhotoTourism, 23× faster than AsymGS (abstract). Relevant if an epoch has mixed exposure/lighting.
- **SHIN: Scalable Hierarchy for Incremental 3DGS.** R. Koo, Y.-G. Kim, E.-S. Ryu. arXiv 2611.10652. https://arxiv.org/abs/2611.10652 — base + additive enhancement layers for progressive streaming (abstract).
- **Mitigating SM-Level Load Imbalance in 3DGS on GPUs.** J. Ryu, H.-J. Yoo. arXiv 2611.12319. https://arxiv.org/abs/2611.12319 — scheduling-only change, up to 2.93× faster alpha blending on a large urban scene, no retraining (abstract).
- **MatrixSplat.** Y. Zhang et al. arXiv 2611.15153. https://arxiv.org/abs/2611.15153 — Tensor-Core feature rendering for semantic 3DGS (abstract).
- **UAV Path Planning for Outdoor High-Voltage Transmission Line Inspection Based on Point Cloud Data (MA-TOC).** X. Fang, L. Zhu, F. Lyu. *Engineering Research Express*, 2026-11-11. https://doi.org/10.1088/2631-8695/aec0ff — LiDAR point cloud → safety-constrained 3D environment → metaheuristic planner compared with APF, RRT, RRT*, A*; the abstract gives no numbers.
- **DroneDiffusion.** I. Valuev et al. arXiv 2611.15277. https://arxiv.org/abs/2611.15277 — diffusion local planner with CHOMP guidance over an ESDF; collision rate 14.7 % → 7.8 % (abstract). Onboard-perception, not DEM planning.
- **Informative Path Planning with Gaussian Processes: Error Bounds, Algorithms, and Benchmarks.** K. Jakkala et al. arXiv 2611.16877. https://arxiv.org/abs/2611.16877 — argues predictive variance is the right IPP objective; GreedyCover analysed (abstract).

---

## Shared this week / watch list & implementation notes
Verified 2026-11-16. Verdicts kept unless a fact failed.

**CesiumJS 3D Tiles vector support (promised implementation item) — verified against `CHANGES.md` on `main`, with corrections:**
- **1.142 (2026-06-01):** experimental `EXT_mesh_polygon` glTF and `3DTILES_content_gltf_vector` draft 3D Tiles extensions (#13478); **`MVTDataProvider` (Mapbox Vector Tiles loaded as 3D Tiles) was added here**, plus `GeoJsonPrimitive`.
- **1.144 (2026-08-01):** draping clamped vector tile polygons/polylines onto terrain (#13577).
- **1.145 (2026-09-02):** draping onto 3D Tiles; `heightReference` on `MVTDataProvider.fromUrl` to drape MVT onto terrain, 3D Tiles or both (#13727); same for `GeoJsonPrimitive` (#13711); `widthUnits` metres for draped lines (#13703). So "MVT loader in 1.145" should read "MVT loader 1.142, draping over terrain + 3D Tiles 1.145".
- **1.148 (dated 2026-12-01, unreleased section):** experimental `Cesium3DTileset` option `vectorGeoJson` loading `MAXAR_content_geojson` tiles as vector primitives (#14007) — confirmed. **Also new and relevant:** Custom Shaders in Gaussian Splat tilesets (#13418) — a route to colour the Kaslo splat by change/epoch in the viewer; picking fixes for clamped vector tilesets (#13917). **Breaking:** builds now target ES2022 (#14023).
- **Test (unchanged):** tippecanoe → MVT/PMTiles of PMBC parcels + flight lines, loaded with `MVTDataProvider.fromUrl({heightReference: …})` over the LidarBC DEM terrain and the Kaslo splat tileset. Draping onto *splat* tilesets is untested — the changelog says "3D Tiles" generally.

**WebODM splat support — verified; verdict: strong fit, QC path vs LidarBC.**
- Repo now lives at **WebODM/WebODM** (old OpenDroneMap/WebODM URL redirects), AGPL-3.0.
- v3.3.0 (2026-09-05 11:17 MST) "Feat: Gaussian Splatting" #2017: download training data (compatible with OpenSplat, Brush, others), upload splats, auto-tile to `.RAD` via uav4geo/Splat-Tools, view and measure with Potree tools. v4.0.0 (2026-11-04 14:25 MST): platform upgrade (Django LTS, Postgres 18, Python 3.14, Ubuntu 24.04; "30 % faster tiling").
- **New in window:** v4.0.1 (2026-11-14 20:31 MST) — "Apply task crop in Potree High Quality splat mode" (#2053).
- JPEG-only and no spherical cameras confirmed in `app/splats.py` (non-.jpg/.jpeg shots raise "only JPEG images are supported"; spherical/equirectangular "have no COLMAP equivalent"). So: Mini 5 Pro JPEGs fine; DNG and GoPro Max equirectangular are not.

**OSM2World — verified (no release; follow-up not needed, first time in a digest).** tordanik/OSM2World, MIT, 848 stars, last commit 2026-11-10 ("Tolerate fractional roof levels…"), pushed 2026-11-13, no tags/releases. README: exports glTF/glb, OBJ and POV-Ray, generates 3D Tiles. Implementation note: modelled (not measured) OSM context layer of buildings/roads around the Kaslo splat in Cesium; OSM data is ODbL, so carry "© OpenStreetMap contributors" attribution; Kaslo coverage is probably thin, so check building/roof tags before investing.

**deck.gl-raster — verified (follow-up: recommended in the 11-11 direction note).** developmentseed/deck.gl-raster v0.10.0, 2026-11-09 10:53 MST, MIT. Breaking changes (`!`): COGs opened via `COGSource` (#799), `MultiCOGSource` (#801), `MosaicLayer` items-as-data (#804), GeoZarr via `ZarrSource` (#812), COG reads through a new range reader (#807). Added a GPU hillshade example of Mapterhorn PMTiles (#817). Verdict unchanged: 2D DEM/slope/DoD COG viewer, not the splat view; pin the version.

**Frankensplat (OfflineTools) — verified; verdict: manual preview/QC only.** offlinetools.io/frankensplat: browser trainer that accepts photos, ZIP, PLY or a COLMAP sparse reconstruction and exports a splat (or splat + training data); notices list PlayCanvas 2.24.1 and WebGPU utilities. ToS "Updated November 12, 2026": free for commercial or non-commercial use only if "an actual human operates it" via offlinetools.io or dot3d.app; "Headless, scripted, robotic, bot… or other automated use is not permitted"; no reverse engineering; processing is local (files not uploaded). The "1.7–2× faster than LichtFeld" figure is a vendor claim from the shared post; I did not find it on the page.

**NVIDIA Déjà View (DVLT) — verified (follow-up: in the 11-11 direction note).** arXiv 2605.30215 (v1 2026-05-28); nv-tlabs/dvlt. Code "mostly" Apache-2.0; weights (`nvidia/dvlt`) under the NVIDIA License, non-commercial research/evaluation only; VGGT-derived files are under the VGGT License. Verdict unchanged: personal-eval pose initialiser/sanity check only.

**Kosmo-GFM — ⚠ the "no code/weights found" note FAILED verification.** arXiv 2611.16840 (2026-11-12 07:17 MST). Code **is** public: https://github.com/KosmoResearch/Kosmo-GFM (created 2026-11-05, pushed 2026-11-13, Apache-2.0 for original code, "VGGT use restrictions also apply", README: "Weights and datasets require separate licenses"), and checkpoints are on https://huggingface.co/KosmoResearch/Kosmo-GFM (tagged apache-2.0 on the Hub, which conflicts with the README sentence — treat weight terms as unclear). The repo provides inference for GFM, Camera-Condition GFM, GFM 4D and MVLoMA; **"The full PoseEngine and Gaussian Splatting pipelines… are not included"**, and exports are "at relative scene scale". Paper numbers (abstract): PoseEngine best pose AUC@1/3/5° over 34 scenes, 14.07 h cumulative vs GLUEMAP's 69.67 h; PoseEngine Flash 2.62 h. Updated verdict: still a watch item / possible COLMAP pose aid, now testable for personal evaluation (GFM only, not PoseEngine); not metric, no aerial test; resolve the weights licence before any itsthesheet use.

**SplatAnything — verified (follow-up: in the 11-11 direction review as Q7.4).** zju3dv/SplatAnything, arXiv 2611.08264 (v2 2026-11-08). `License.txt` is "Project Registration License (PRL) v1.0": research/education/evaluation/personal use free without registration; any company or organisation "Project Use" (commercial or not, internal or external) must be registered first. Verdict unchanged: previews / GoPro Max 360 tests.

**World Labs Atlas — verified; verdict: preview/flythrough only.** Opened to everyone on 2026-11-12 (eWeek; Artificially Nerdy quoting World Labs' X post: reconstruct "from as many as 64 inputs", export images, video or 3D Gaussian splats). worldlabs.ai/atlas lists Viewfinder, Chisel, Splats to Mesh, Relight, and a developer API with Blender integration. One secondary report (Creative AI News) says a finished splat scene costs $5 and free-account output belongs to World Labs — **not checked against World Labs' own terms**; check before using any output commercially. Generative, not metric.

**GEOBench-VLM — verified; verdict: low priority, geometric diffs stay the truth.** arXiv 2411.19325 (v1 2024-11-28, updated 2025-03-12). Abstract: >10,000 manually verified instructions; best model LLaVA-OneVision "only 41.7 % accuracy on MCQs", about double random guessing. Repo https://github.com/The-AI-Alliance/GEO-Bench-VLM (HTTP 200). The "31 tasks" figure isn't in the abstract; I didn't re-verify it.

**Speridlabs Iris-Z (via LibreYOLO 1.8.0) — verdict: watch only, non-commercial.** Verified against https://www.libreyolo.com/docs/models/speridlabs-iris-z. FLUX.2 fine-tune that jointly denoises image + depth. Paper: Cañada & Garabito 2026, [arXiv 2611.16010](https://arxiv.org/abs/2611.16010) (HTTP 200). Sizes: 9B (~18 GB + 9 GB text encoder) and 32B (~64 GB + 48 GB). Depth output is relative `log_depth`, not metric, in 4 steps. Weights under the FLUX Non-Commercial License (no commercial or production use); LibreYOLO code MIT; SDK Apache-2.0; upstream https://github.com/speridlabs/iris-z-sdk. The shared post's "beats MoGe" claim is unverified. Use: personal-eval monocular depth prior only; not for itsthesheet.

### Follow-up: PKU-GS UAV capture protocol (DOI 10.1145/3767308.3838664)
The PDF in `requests/2026-11-11-direction-review/10.1145_3767308.3838664.pdf` (ACM MM '26, CC BY 4.0) was read with pdftotext. Quoted protocol details (§3.1–3.3):
- **Platform/format:** "All data are captured by a DJI Mavic 3 Pro UAV and recorded at 4K resolution" (video), at Guangzhou Higher Education Mega Center "under relatively stable conditions".
- **Trajectory/altitude:** four flight modes "M = {NL, NH, FL, FH}, corresponding to near-low, near-high, far-low, and far-high acquisition", treated as disjoint view subsets. **No numeric altitudes, distances, speeds, overlaps or trajectory shapes are given** in the paper body.
- **Frame sampling:** trim the first 2 s of each video (takeoff instability), then FFmpeg uniform extraction of **K = 400 frames per trimmed video** at equal intervals, exported as PNG.
- **Poses/training:** COLMAP inside Nerfstudio on a 12-core CPU / 80 GB RAM workstation, "about 18 hours per scene on average"; training/eval on NVIDIA A100; 20 scenes held out as the test set.
- Lighting: "stable natural lighting eliminated the need for additional color correction". The abstract promises ablations on image format, training steps, number of views and coordinate normalisation, but they are not in the 8-page body I read.
- Takeaway for Kaslo: the near/far × low/high multi-altitude idea is supported qualitatively only; it gives no settings to copy. Item closed unless a supplement appears.

---

## New tools/libraries worth tracking (verified versions and dates)

| Tool | Version / change | Date (MST) | What's relevant | Source |
|---|---|---|---|---|
| **PX4 (main, unreleased)** | PR #29619 "add optional support for non-flat terrain for MC, FW and VTOL" in SIH; #29778 follow-up | merged 2026-11-11 22:49 / 2026-11-12 05:54 | SITL can load a **GeoTIFF DEM** (`PX4_SIH_TERRAIN=/path/dem.tif`); distance sensor ray-casts the terrain | https://github.com/PX4/PX4-Autopilot/pull/29619 |
| **ArduPilot (master)** | PR #35077 `FLOW_ALT_MIN` | merged 2026-11-15 01:29 | EKF3 stops fusing optical flow below the sensor's min focus height above terrain | https://github.com/ArduPilot/ardupilot/pull/35077 |
| **PDAL (main + 2.10-maintenance)** | PR #5171 / backport #5177 | merged 2026-11-09 16:46 / 16:53 | Fixes **reversed linear-interpolation weights in `filters.georeference`** that produced wrong interpolated altitude/timestamps | https://github.com/PDAL/PDAL/pull/5171 |
| **WebODM** | v4.0.1 | 2026-11-14 20:31 | Task crop applied in Potree HQ splat mode | https://github.com/WebODM/WebODM/releases/tag/v4.0.1 |
| **deck.gl-raster** | v0.10.0 (breaking) | 2026-11-09 10:53 | See shared section | https://github.com/developmentseed/deck.gl-raster/releases/tag/v0.10.0 |
| **SuperSplat** | v3.8.0 / v3.8.1 | 2026-11-11 04:48 / 2026-11-12 07:45 | Log-spaced sort keys + anti-aliased splat rendering (#1097); Min Splat Size control; WebMCP render_view tools; true opacity >1 from splat-transform | https://github.com/playcanvas/supersplat/releases |
| **splat-transform** | v3.11.0 / .1 / .2 | 2026-11-10 14:41 / 15:14 / 2026-11-12 07:06 | SOG v3 and opacity above 1 (#370); glb reader (#360); splat model recorded in lod-meta.json | https://github.com/playcanvas/splat-transform/releases |
| **hotosm/drone-tm** | 2026.12.1 / 2026.13.0 | 2026-11-09 10:09 / 2026-11-15 10:17 | Hotfix; **interactive flight checklists in the flight planner** (#924), planner per task area (#925) | https://github.com/hotosm/drone-tm/releases/tag/2026.13.0 |
| **MAVSDK** | v4.2.0 | 2026-11-12 15:19 | Flight-mode discovery plugin, MAVLink 2 message signing, time-sync state | https://github.com/mavlink/MAVSDK/releases/tag/v4.2.0 |
| **TiTiler** | 2.4.1 | 2026-11-16 02:11 | Maintenance/dependency release | https://github.com/developmentseed/titiler/releases/tag/2.4.1 |
| **lazrs (PyPI)** | 0.9.0 | 2026-11-16 04:08 | New minor of laspy's LAZ backend; no release notes found — pin and test before upgrading | https://pypi.org/project/lazrs/0.9.0/ |
| **COLMAP (main)** | PR #5006 | merged 2026-11-10 01:51 | SfM visibility-pyramid CPU optimisation (bookkeeping probe 1.395 → 0.640 ms on Linux) | https://github.com/colmap/colmap/pull/5006 |
| **LichtFeld-Studio** | `model-llmdet-tiny-v1` (pre-release model asset) | 2026-11-12 06:10 | Model asset only; app still v0.5.4.2 | GitHub Releases |
| **3DGS-Matcher**, **Kosmo-GFM** | new repos | see items 4 and shared section | Splat registration; GFM inference | GitHub |

**PX4 SIH terrain (highlight):** per the PR, tested at Zürich with Copernicus GLO-30 (30 m) and swissALTI3D (2 m, EPSG:2056); the simulated distance sensor agreed with an independent GDAL ray cast within 3.1 m (90th percentile) on the 30 m DEM and 0.4 m on the 2 m DEM; a quad landing on a slope rested at 660.0 m vs 658.7 m from GDAL. Projected CRSs are resampled once to WGS84 with PROJ. Implementation note: a LidarBC 1 m DEM GeoTIFF (projected CRS, which the PR says is resampled to WGS84) clipped around Kaslo could drive SITL terrain-following tests of flypath missions — but resample/clip first (a full 1 m tile set will be large), and note SITL terrain support needs libtiff/libgeotiff/PROJ and only builds for `px4_sitl` when found. Not in a release yet (latest v1.18.0-rc1).

**PDAL #5171:** if any pipeline uses `filters.georeference` (trajectory-based georeferencing of raw scans), upgrade once 2.10.3 ships; LidarBC users of delivered LAZ are unaffected.

**No new release in window (verified 2026-11-16):**
- PDAL 2.10.2, python-pdal 3.5.5, laspy 2.7.0, Open3D 0.20.0, OMPL 2.0.2 (no merged PRs in window)
- PX4 v1.18.0-rc1; ArduPilot latest tag Tracker-4.7.2
- gsplat 1.5.3 (no merged PRs in window), nerfstudio 1.1.5, pycolmap 4.2.1, GLOMAP 1.2.0, OpenSplat 1.2.2, Brush 0.3.0, Spark 2.4.0
- ODM 3.6.2, PotreeConverter 2.1.5, GDAL 3.13.3, py4dgeo 1.2.1, CloudCompare v2.14.beta3
- lidR 4.3.3 (CRAN 2026-09-15), whitebox 2.3.6, whitebox-workflows 2.0.6
- CesiumJS 1.147 (1.148 dated 2026-12-01 in CHANGES.md), 3DTilesRendererJS v0.5.4

**LidarBC:** no new LidarBC/GeoBC release dated Nov 9–16 turned up in a web search; the latest coverage figure found is still the September 2026 bulletin (211,974 km², via canquery.com, 2026-10-25).

**Action items for Lucas's own code:**
1. Default COLMAP to a single shared camera per Mini 5 Pro flight and log a LidarBC stable-ground distance alongside reprojection error (item 6).
2. Prototype 3DGS-Matcher as the epoch-to-reference fine registration on two Kaslo epochs, with `--min-alpha` filtering and the build footprint masked (item 4).
3. Try `MVTDataProvider` + `heightReference` draping of PMBC parcels/flight lines over DEM and splat in CesiumJS 1.147; plan for 1.148's ES2022 target and splat custom shaders.
4. Optional: SITL terrain-following test with a clipped LidarBC DEM once PX4 #29619 is in a release.

---

## Repo copy
A copy of this digest belongs at `docs/research/2026-11-16-lidar-aviation-digest.md` in `docs/research` in this repository. Nothing was posted or emailed.

## Library pulls (UBC library bot)
Requested from UBC library bot on 2026-11-16 (top 3 above); results will land in this folder.
