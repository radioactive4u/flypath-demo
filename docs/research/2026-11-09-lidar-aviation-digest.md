# LiDAR + Aviation + Gaussian Splatting Digest: 2026-11-09

**For:** Lucas Crawford / Terrably Runed (LidarBC ~1 m DEM flight-planning apps; DJI Mini 5 Pro; Kaslo, BC; multi-epoch COLMAP + gsplat construction monitoring)
**Coverage window:** 2026-11-02 to 2026-11-09. Two "also noted" arXiv items were first submitted on 2026-10-31 / 2026-11-01 UTC but were announced in the Nov 3 listing, so they were missed by the 11-02 digest's sweep; they are flagged as such. Item 1 carries a Crossref publication date of 2026-11-01, but its DOI was registered on 2026-11-02 and it is not in any earlier file.
**Generated:** Mon 2026-11-09 ~10:30 MST (America/Vancouver, UTC-7). All times below are converted from UTC to MST.
**Dedup:** I checked against every file in this folder: `2026-10-31-lidar-aviation-digest.md`, `2026-11-02-lidar-aviation-digest.md`, both 11-04 addenda, `2026-11-05-nov03-05-open-research-scan.md`, `2026-11-05-faib-lidar-forest-products.md`, `2026-11-06-metrictrail-notes.md`, the 11-01 and 11-03 notes, `README.md` and `papers.csv`. I matched by DOI (146 seen), arXiv ID (110 seen), repo and title. None of the items below appear in those files.

## How this was checked
- **Discovery:**
  - arXiv API (`export.arxiv.org`, `submittedDate:[202611020000 TO 202611092359]`), plus the full `/list/{cs.RO,cs.CV,eess.SY,cs.GR,eess.IV,physics.geo-ph}/pastweek` listings (1,587 entries, announcements Nov 3 to Nov 9), keyword-filtered
  - Crossref (`from-created-date:2026-11-02`, 18 topic queries)
  - GitHub Releases / merged-PR search, PyPI JSON and CRAN for tools
  - One web search each for LidarBC news and 3DGS tool news
- **DOIs and URLs:** every DOI below was resolved with `curl https://doi.org/<doi>` and returned HTTP 302 to the publisher or arXiv. Every arXiv, GitHub and project-page URL returned HTTP 200 on 2026-11-09. MDPI, ACM DL and IEEE landing pages block scripted requests (403/202), so for MDPI I give the open `mdpi-res.com` PDF links, which returned HTTP 200 and were read in full.
- **Numbers:** every number is quoted from the paper's full text or abstract, or from the repo README/PR named next to it. Where I only read the abstract, I say so. I have not added or tuned any setting myself.
- **Gaps:** OpenAlex returned HTTP 429 on every call, so I couldn't run it. Springer and ACM full texts weren't reachable by script. Journal items from Nov 7 to 9 are probably under-indexed in Crossref.
- **Working files:** raw results, PDFs and text extracts are in `work/scan-1109/` (new folder; nothing existing was touched).

---

## Top 3 for full-text pull
1. **Matsubara, Sugimoto & Saito 2026, "Efficient partial updates for 3D Gaussian Splatting to reflect real-world scene changes", *Multimedia Tools and Applications*.** https://doi.org/10.1007/s11042-026-21998-w
   - Paywalled (Springer), and the linked code repo returns 404. Pull it for the ROI caching method and the timing tables. It's the closest match to per-epoch splat updates at Kaslo.
2. **Papadopoulou, Kavroudakis & Papakonstantinou 2026, *Geomatics* 6(6):131.** https://doi.org/10.3390/geomatics6060131
   - OA, CC BY 4.0. The PDF is already in `work/scan-1109/geomatics131.pdf`. A full read is worth it for equations 1–7 (the density model) and the per-site deviation tables, to build a density calculator.
3. **Xie et al. 2026, "PKU-GS: A Large-Scale UAV-Based Real-World Dataset and Benchmark for 3D Gaussian Splatting Compression", ACM MM '26.** https://doi.org/10.1145/3767308.3838664
   - ACM DL blocks scripts. Pull it for the UAV capture protocol (altitude, trajectory and frame-sampling details aren't on the project page).
   - Alternate: Lai et al. 2026, IEEE Access, https://doi.org/10.1109/ACCESS.2026.3748976. OA, and the PDF is already in `work/scan-1109/ieee.pdf`.

---

## Section A: LiDAR / DEM flight planning and terrain

### 1. From Flight Planning to Field Reality: UAV LiDAR Point Density Requirements for Scale-Consistent 3D Geovisualizations
**Authors and year:** Ermioni Eirini Papadopoulou, Dimitrios Kavroudakis, Apostolos Papakonstantinou, 2026.
**Venue:** *Geomatics* 6(6):131 (MDPI), CC BY 4.0. Crossref publication date 2026-11-01; DOI registered 2026-11-02.
**Link and DOI:**
- DOI: https://doi.org/10.3390/geomatics6060131
- OA PDF: https://mdpi-res.com/d_attachment/geomatics/geomatics-06-00131/article_deploy/geomatics-06-00131.pdf

**Summary:** The paper builds a chain from cartographic scale to required point density to drone-LiDAR flight parameters. It derives an effective multi-strip density, D_eff = PRF / ([2·v·h·tan(θ/2)]·(1−o)) (Eq. 7), and checks it against 15 acquisitions at 10 sites in Greece and Cyprus (DJI Zenmuse L1/L2 on M300/M350), plus six height/speed scenarios at one site. Measured density deviated from planned density by −49.3 % to +173.8 %, and 13 of 15 datasets supported a finer scale than planned.

**Key numbers (from the full text):**
- **Scale to density (Table 2):** 1:250 → 1024 pts/m²; 1:500 → 256 pts/m².
- **Scenario table (Table 3, L1):**

  | Height | Speed | DJI Pilot 2 density | Eq. 7 density |
  |---|---|---|---|
  | 50 m | 2 m/s | 943 pts/m² | 1134 pts/m² |
  | 70 m | 6 m/s | 225 pts/m² | 270 pts/m² |

- **DJI Pilot 2 bias:** its single-pass estimate runs about 16.67–16.9 % below Eq. 6. The authors read it as a conservative lower bound; it uses sidelap only to set line spacing.
- **Deviation by setting (Table 7):**
  - Riverine/riparian: −15 % to +46 %
  - Coastal sandy: −49 % to +174 %
  - Artificial/rocky: −45 % to +137 %
- At Eresos, Scenario 4 (70 m, 2 m/s) was judged the most effective.

**Why it matters for BC LiDAR flight-planning apps:**
- It's a published, validated formula for a "target density / target map scale → AGL + speed + sidelap" calculator, the core of any LiDAR-acquisition planner.
- The per-setting deviation ranges argue for showing a density band rather than a single number. Over steep Kootenay slopes, effective AGL (and so density) varies along a strip.

**Implementation note:**
- Implement Eq. 7 with h taken per sample from the LidarBC 1 m DEM: AGL = planned altitude − DEM. Report the min/median/max predicted density along each strip.
- Validate against delivered LidarBC tile density with PDAL `filters.hexbin` or `info --stats`.
- The coefficients are for Livox-type L1/L2 sensors in repetitive scan mode. The paper notes that non-repetitive (rosette) mode breaks the regular-scan assumption.

### 2. Systematic Evaluation of Multi-View Configurations for UAV Photogrammetry: Balancing Reconstruction Accuracy and Processing Efficiency
**Authors and year:** Yen-Ru Lai, Wan-Leng Ke, Chien-Liang Liu, Shu-Ya Chien, Yi-Chang James Tsai, Ching-Ming Lai, 2026.
**Venue:** *IEEE Access* 14:169594–169605, CC BY 4.0. Published 2026-11-02; current version 2026-11-06.
**Link and DOI:**
- DOI: https://doi.org/10.1109/ACCESS.2026.3748976 (resolves to https://ieeexplore.ieee.org/document/11769900/)

**Summary:** The study tests 56 viewing configurations (nadir plus across-track obliques at view zenith angles of 5–45° in 5° steps), all flown on the same lines. Setup:
- DJI M350 RTK + Zenmuse P1 with 35 mm lens
- 80 m AGL, 8 m/s, nominal 80 % forward / 65 % side overlap, GSD ≈ 1.2 cm
- Processed in iTwin Capture Modeler 24.1 and scored against 37 checkpoints

**Results:**

| Configuration | Elevation RMSE | Processing time |
|---|---|---|
| Nadir only | 34.42 mm | 16.4 ± 0.4 h |
| 0° ± 30° | 8.97 mm | 22.0 ± 0.9 h |
| 0° ± 45° | 10.30 mm | 21.4 ± 0.7 h |
| 0° ± 30° ± 45° (triple) | — | 35.4 ± 0.8 h |
| All angles | no overall gain | 114.6 ± 2.3 h |

**Why it matters for BC LiDAR flight-planning apps:**
- This is quantified support for a default capture preset of "nadir grid + one symmetric oblique pair (~30°)" instead of "every angle".
- Most of the accuracy gain comes for about 34 % more processing time.
- The authors note the gains are biggest near and outside the control network, which matters for Kaslo sites with few GCPs.

**Implementation note:**
- Add a planner preset that reuses the nadir lines and tilts the gimbal to ±30° across-track. This matches the paper, which applied no VZA-specific line-spacing change.
- Warn users that effective oblique overlap differs from the nominal nadir overlap.
- Caveat: the site is flat and low-relief, so results on steep terrain are untested. Treat 30° as a starting point and verify it on Kaslo with checkpoints.

### 3. LiDAR-Constrained Multi-Temporal UAV Monitoring of Glacier Terminus Retreat and Secondary Landslide Evolution at Hailuogou Glacier, Mt. Gongga, China
**Authors and year:** Jiajun Zhang, Yixiang Du, Weike Zhang, Qian Zhou, Bo Zhang, Mingjun Li, Yuhao Yang, Liying Huang, Jialun Cai, 2026.
**Venue:** *Remote Sensing* 18(21):3841 (MDPI), CC BY 4.0. Published 2026-11-08.
**Link and DOI:**
- DOI: https://doi.org/10.3390/rs18213841
- OA PDF: https://mdpi-res.com/d_attachment/remotesensing/remotesensing-18-03841/article_deploy/remotesensing-18-03841.pdf

**Summary:** Six UAV photogrammetry epochs (2018–2022, 300–350 m flight height, 80 %/70 % overlap, GSD 3.30–10.76 cm) were placed in a common frame without field GCPs:
- Reference features were taken from a 2022 airborne LiDAR survey and the oblique model.
- DEMs were differenced with a stable-terrain detection limit: LoD95 = 1.96·√(NMAD₁² + NMAD₂²).

The 2022 UAV DEM against the LiDAR DEM over stable ground gave mean 0.087 m, RMSE 0.218 m, NMAD 0.144 m and LoD95 0.427 m. Ground used SMRF (slope 0.25, window 18.0, threshold 0.5, scalar 1.25) and DEMs at 0.25 m.

**Why it matters for BC LiDAR flight-planning apps:**
- It's a published recipe for the exact Kaslo problem: use a single airborne LiDAR epoch (LidarBC) as the absolute reference for repeated drone epochs that lack GCPs.
- Change below LoD95 is then suppressed with a defensible threshold.

**Implementation note:**
- Mirror it in the itsthesheet.ca change pipeline:
  - PDAL `filters.smrf` with the parameters above as a starting point.
  - Rasterise each epoch's ground to a common grid.
  - Compute NMAD over a hand-drawn stable-area mask (roads, rock, foundations) against the LidarBC DEM.
  - Mask |Δh| ≤ LoD95.
- The SMRF parameters were tuned for alpine glacier/moraine terrain. Re-tune for Kaslo.
- Data is available from the authors on request only, with no code.

### 4. Extensions to the Dubins Airplane Method: Flight Performance Constraints in Uniform Wind (+ EDuPlane code)
**Authors and year:** Simon Schopferer (DLR Institute of Flight Systems), 2026.
**Venue:** arXiv preprint, v1 2026-11-05 06:28 MST. Accepted for publication in *IEEE Transactions on Aerospace and Electronic Systems* (per the paper).
**Link and DOI:**
- arXiv: https://arxiv.org/abs/2611.08004 (DOI 10.48550/arXiv.2611.08004)
- Code: https://github.com/DLR-FT/eduplane (Python; README SPDX header says Apache-2.0; repo created 2026-11-05)

**Summary:** The paper gives closed-form links between flight-performance limits (load factor, thrust, lift coefficient) and kinematic constraints. It builds iterative 3D Dubins-airplane planners with trochoidal turns in uniform wind, offering constant vertical speed, constant thrust and rapid-descent variants with no numerical trajectory discretisation.

Over 1000 random problems (VA 15–20 m/s, wind 0–10 m/s), median runtimes from Table III:
- 2D trochoidal paths: 2 ms
- 3D trochoidal paths with constrained vertical speed: 28 ms
- Constant-thrust variants: about 190 ms (max 1521 ms)

**Why it matters for BC LiDAR flight-planning apps:**
- For fixed-wing, VTOL-cruise and GA-style planning in Kootenay valleys, this is an open, citable local planner.
- It produces wind-correct, climb-limited connecting segments. A DEM-clearance check, or a global planner such as BIT*, can then string these together.
- It complements the UBC MCTS planner from the 11-02 digest, which had no code.

**Implementation note:**
- `pip install .` from the repo. The entry point is `notebooks/2026-TAES_ExtDubinsAirplane.ipynb`.
- Wrap it as an edge generator:
  - Sample each candidate trajectory at 0.1 s.
  - Check AGL against the LidarBC DEM plus margin.
  - Reject on violation.
- Also note OMPL PR #1484 (tools section), which fixes trochoid endpoint errors in OMPL's own `TrochoidStateSpace`.
- This doesn't apply to the Mini 5 Pro, a multirotor. It's for fixed-wing and GA modes only.

---

## Section B: 3DGS / capture (4 items)

### 5. Efficient partial updates for 3D Gaussian Splatting to reflect real-world scene changes
**Authors and year:** Tomoya Matsubara, Maki Sugimoto, Hideo Saito (Keio University), 2026.
**Venue:** *Multimedia Tools and Applications* 85(11):830 (Springer), published 2026-11-03. Paywalled.
**Link and DOI:**
- DOI: https://doi.org/10.1007/s11042-026-21998-w
- Project page: https://tomoya-matsubara.github.io/partial-gs

**Summary:** The method isolates a region of interest around a real-world change and re-optimises only that region of an existing 3DGS scene. It caches the colour contributions of Gaussians in front of and behind the ROI along the affected rays, then runs a final full-scene pass to clean up boundary artefacts. The abstract reports up to 60.1 % faster training and over 47 % less average GPU memory, "with minimal impact on visual quality".

**Why it matters for BC LiDAR flight-planning apps:**
- On a construction site, most of the scene (terrain, trees, neighbours) is unchanged between epochs.
- Updating only the build footprint could make weekly Kaslo epochs cheaper than full retrains, while keeping the unchanged background byte-identical. That helps splat-to-splat differencing.

**Implementation note:**
- **Code is not available yet.** The project page links `github.com/Tomoya-Matsubara/partial-gs`, which returned 404 (private or not yet published).
- Experiments used Blender Archiviz (synthetic indoor), so aerial and outdoor behaviour is unverified.
- Until code appears, approximate the idea in gsplat: load the previous epoch, freeze Gaussians outside an ROI box (the build footprint from the LidarBC parcel), and train only the inside. Then compare against a full retrain.

### 6. AffineGS: Unlocking Accurate Geometry in 3DGS via Spatially Varying Affine Rectification
**Authors and year:** Tze Ho Elden Tse, Jizong Peng, Richard Chen, Angela Yao, 2026.
**Venue:** arXiv preprint, v1 2026-11-05 02:27 MST. Accepted to NeurIPS 2026.
**Link and DOI:**
- arXiv: https://arxiv.org/abs/2611.07709 (DOI 10.48550/arXiv.2611.07709)
- Project page: https://eldentse.github.io/AffineGS/
- Code: https://github.com/eldentse/AffineGS (Apache-2.0, last pushed 2026-11-06)

**Summary:** The authors show that monocular depth networks have region-dependent, piecewise-linear distortions, so the usual single global scale/shift alignment for depth-supervised 3DGS warps geometry. AffineGS fits spatially varying, edge-aware affine fields to rectify the monocular disparity, and adds a normal-aware regulariser. The abstract claims substantially better geometric accuracy while keeping photometric quality; I read the abstract and README only, with no tables.

**Why it matters for BC LiDAR flight-planning apps:**
- Splat geometry is what gets differenced against the LidarBC DEM and between epochs.
- The key lesson carries over to LiDAR-supervised training too: one global scale/shift between a depth prior and the scene is not enough.
- It also gives a sensor-free geometry boost for areas LidarBC doesn't resolve, such as new structures built after the LiDAR flight.

**Implementation note:**
- The repo is built on Nerfstudio + DN-Splatter and pins `nerfstudio==1.1.3`, `gsplat==1.0.0`, Python 3.8, PyTorch 2.1.2 and CUDA 12.1. That's older than Lucas's gsplat 1.5.3, so use a separate conda env (README).
- **Licence caveat:** it uses Depth-Anything-V2-Large weights, which the README says are **CC-BY-NC-4.0**. That's a problem for paid Terrably Runed work; swap in a commercially licensed depth model or the LidarBC-rendered depth.

### 7. Hierarchical Incremental Beta Splatting for Online Reconstruction (HIBS)
**Authors and year:** Linus Franke (University of Würzburg), 2026.
**Venue:** arXiv preprint, v1 2026-11-05 09:52 MST. Accepted to WACV 2027.
**Link and DOI:**
- arXiv: https://arxiv.org/abs/2611.08288 (DOI 10.48550/arXiv.2611.08288)
- Project page: https://linus-franke.com/hibs/
- Code: https://github.com/lfranke/hibs (repo created 2026-11-05; licence shown as "Other")

**Summary:** HIBS reconstructs during capture from an unposed image stream. It replaces Gaussians with beta kernels whose shape parameter acts as a geometry-confidence dial, and adds:
- confidence-aware spawning from multi-view depth agreement
- error-driven relocation
- a closed-form merge that builds an LOD hierarchy

On Mip-NeRF 360 under the on-the-fly protocol, it reports up to +0.8 dB PSNR and up to 40 % less optimisation time.

**Why it matters for BC LiDAR flight-planning apps:**
- A near-real-time splat of the frames just flown is a coverage QA tool. You can spot holes (eaves, under-canopy, the far side of a structure) and re-fly before leaving Kaslo, rather than finding gaps after a full COLMAP + gsplat run at home.

**Implementation note:**
- Per the README: Linux with GCC 10–14, CUDA 12.8, Python 3.11, PyTorch 2.11.0. Registration and BA come from the i3DGS submodule.
- Run `python train.py -s <scene> -m <out>`, adding `--large_scene` for scenes that exceed VRAM. Output `hierarchy.ply` uses the standard 3DGS layout.
- Test it on a laptop GPU against a Mini 5 Pro frame sequence.
- Read the licence file before any commercial use.

### 8. PKU-GS: A Large-Scale UAV-Based Real-World Dataset and Benchmark for 3D Gaussian Splatting Compression
**Authors and year:** Liang Xie, Kaihong Yu, Songlin Fan, Le Wang, Kangli Wang, Zhiyi Pan, Wei Gao (Peking University and others; author list from the project page), 2026.
**Venue:** Proceedings of the 34th ACM International Conference on Multimedia (MM '26). Published 2026-11-09 (ACM DL).
**Link and DOI:**
- DOI: https://doi.org/10.1145/3767308.3838664
- Project page: https://ykh6666.github.io/PKUGS/

**Summary:** The dataset has 188 UAV-captured real-world scenes, with 8.64 million images and more than 20 TB of data (abstract). It covers buildings, sports fields, natural landscapes, waterfronts and bridges, and comes with a unified pipeline from video sampling through pose estimation, 3DGS training and novel-view and compression evaluation. The project page benchmarks HAC++, PC-GS, Octree-GS and other methods on PSNR/SSIM/LPIPS and model size. HAC++ has the best average rank (2.500) in Table 3.

**Why it matters for BC LiDAR flight-planning apps:**
- It's the first large public benchmark of compression on drone-scale splats.
- That's directly relevant to choosing a codec or format for streaming Kaslo splats through Cesium or 3D Tiles, and for checking your own compression against published baselines on aerial scenes.

**Implementation note:**
- Downloads (raw videos and COLMAP + reconstructions, split by category) are Alipan (Aliyun Drive) share links. The page states no licence ("All rights reserved"), so use it for benchmarking only.
- The page doesn't list capture altitude, speed or overlap. Get those from the paper (Top-3 pull).

---

## Also noted (lower priority, verified links)

**Planning / LiDAR / geodesy (A):**
- **Analysis of GNSS Baseline Length Effects on LiDAR-Based UAV Topographic Survey Accuracy Using CORS.** A. Mostafa, M. El Tokhey, Y. Mogahed, T. Hassan. *Mansoura Engineering Journal* 51(6), art. 17, online 2026-11-04 to 05, CC BY 4.0. https://doi.org/10.58491/2735-4202.3562
  - Abstract only; the PDF is behind a Cloudflare challenge. The abstract reports a mean error of 45 cm at a 230 km CORS baseline and good results under 8 km, but the sub-8 km and 70 km values are missing from the abstract text.
  - Relevant to PPK from BC's sparse CORS around Kaslo.
- **Super-resolved DTMs for GEDI geolocation correction.** N. Yuda, S. Shirota. arXiv 2611.09854, 2026-11-06. https://arxiv.org/abs/2611.09854
  - A 10 m DTM fused with a global 30 m DTM and super-resolved to 1 m matched 1 m airborne-LiDAR corrections per track, but not per footprint.
  - A useful caution on using super-resolved DEMs outside LidarBC coverage.
- **Lightweight Path-Aware Frontier Re-ranking for LiDAR-Based UAV Exploration.** D. M. Do et al. arXiv 2611.09561, 2026-11-06 (RIVF 2026). https://arxiv.org/abs/2611.09561
  - Time-bounded RRT* re-ranking of the top-N frontiers: up to 14.1 % shorter trajectories, in warehouse simulations.
- **TPS-A\*: certified collision checking in trajectory parameter space.** J. L. Blanco-Claraco et al. arXiv 2611.09210, 2026-11-06. https://arxiv.org/abs/2611.09210
  - For ground vehicles: median 3 ms per query, and it never overestimates free distance. The certified-clearance idea transfers to corridor checks.
- **LoD-Loc v4: aerial visual localization via panoptic LoD 3D map registration.** S. Peng et al. arXiv 2611.00704, submitted 2026-10-30 23:59 MST (announced Nov 3; slightly older, new to us). https://arxiv.org/abs/2611.00704
  - Fuses OSM + DEM + LoD into a map for GNSS-free drone pose estimation, including building-less rural scenes. No code link found.

**3DGS / SfM (B):**
- **RAOS-GS: Reconstruction-Aware Observation Selection for Bandwidth-Constrained Multi-UAV Gaussian Splatting.** Z. Ding, T. Ma, G. Jia. *Drones* 10(11):828, 2026-11-05, CC BY 4.0. https://doi.org/10.3390/drones10110828
  - Keeps 5.1–7.9 % of observations on Replica and real sequences while staying competitive with 30 % uniform sampling.
  - Needs RGB-D, which the Mini 5 Pro doesn't provide.
  - Data and scripts: https://github.com/jiaguanxin73-debug/Multi-UAV-Gaussian-Splatting (no licence).
- **Unified Loss-Aware Density Control for 3DGS.** T.-Y. Kim, J. Chung, J.-P. Heo. arXiv 2611.02044, v1 2026-11-01 09:47 MST, NeurIPS 2026. https://arxiv.org/abs/2611.02044
  - Taylor-surrogate split/clone/opacity-decay decisions replace heuristic densification and global opacity reset. No code link found.
- **DEAL: Degree-Equalized View-Graph Selection under Tight Pair Budgets.** M. Im, J. B. Choi. arXiv 2611.07498, 2026-11-05. https://arxiv.org/abs/2611.07498
  - Training-free pair selection. On 1DSfM at B = 2N, the registered-image ratio rises from 0.776 to 0.929.
  - Relevant when capping COLMAP matching on 1000+ image Mini 5 Pro sets.
- **AbacusGS: Gaussian Splatting without Per-Splat Sorting.** J. Ding et al. arXiv 2611.01534, submitted 2026-10-31 21:05 MST (announced Nov 3; slightly older, new to us). https://arxiv.org/abs/2611.01534
  - Pre-ordered octree boxes of ≤128 splats: 4.5× faster CPU-sorted rendering at −0.13 dB, with a 17-byte/splat format. Code "will be released".
  - Relevant to web viewers.

---

## New tools/libraries worth tracking (verified versions and dates)

| Tool | Version / change | Date (MST, America/Vancouver) | What's relevant | Source |
|---|---|---|---|---|
| **hotosm/drone-tm** | 2026.12.0 | 2026-11-06 07:48 | No-fly-zone omission; RTH warning; altitude lookup | https://github.com/hotosm/drone-tm/releases/tag/2026.12.0 |
| **hotosm/drone-tm** | 2026.11.1 / 2026.11.2 | 2026-11-03 03:59 / 08:00 | UI text; duplicate-job fix for ScaleODM | GitHub Releases |
| **COLMAP (main branch, unreleased)** | PRs #4936, #4937, #4823 | merged 2026-11-03 06:48, 2026-11-03 15:53, 2026-11-06 14:49 | GPS pose-prior loss default; ENU conversion fix; covariance-weighted rotation averaging | https://github.com/colmap/colmap/pull/4936 , /pull/4937 , /pull/4823 |
| **COLMAP dataset release** | datasets-eth3d-undistorted-v1 | 2026-11-09 03:10 | Cleaner undistorted ETH3D benchmark | https://github.com/colmap/colmap/releases/tag/datasets-eth3d-undistorted-v1 |
| **OMPL (main branch, unreleased)** | PR #1484 | merged 2026-11-06 13:06 | Trochoid state space endpoint fix | https://github.com/ompl/ompl/pull/1484 |
| **CloudCompare** | v2.14.beta3 (pre-release) | 2026-11-03 00:12 | New Cut Pursuit Partition tool | https://github.com/CloudCompare/CloudCompare/releases/tag/v2.14.beta3 |
| **DLR-FT/eduplane** | new repo (no tags) | created 2026-11-05 02:40 | Item 4 | https://github.com/DLR-FT/eduplane |
| **eldentse/AffineGS**, **lfranke/hibs** | new repos (no tags) | pushed 2026-11-05 to 06 | Items 6–7 | GitHub |
| **MipMap Desktop** | 3.3 (proprietary) | blog 2026-11-06 04:54 | Faster GS reconstruction; AT editing; GS measurement; scale/ground-plane calibration; SuperSplat sharing | https://na.mipmap3d.com/blogs/mipmap-desktop-3-3-new-tools-for-gaussian-splatting-measurement-and-sharing/ |

**drone-tm 2026.12.0:**
- **PR #919** "Use no-fly zones correctly" (merged 2026-11-05 12:29) is the main change. Per the PR, no-fly zones could be added before but the waypoint planner never omitted them. Now the Python and JS planners drop no-fly areas from generated plans, and warn if return-to-home from the final waypoint would cross one.
- **PR #920** replaces Nominatim with `pg-nearest-city` for the drone altitude lookup.
- Project-size limit of 5000 default images.
- This is a useful reference implementation of airspace masking for flypath.

**COLMAP main-branch changes:**
- **#4936** fixes the default `prior_position_loss_scale` in the incremental pipeline and mapper from 7.815 to √χ²₀.₉₅,₃ ≈ 2.795. Per the PR, 7.815 put the robust-loss transition at about 7.8σ. **This changes how strongly GPS pose priors are down-weighted** in `pose_prior_mapper` runs once it ships.
- **#4937** skips gravity-only pose priors during ENU conversion and in `model_aligner`. Before the fix, mixing GPS and non-GPS images could throw or feed NaN.
- **#4823** adds opt-in `COVARIANCE` reweighting for global-SfM rotation averaging. The default stays `UNIFORM`.

**OMPL #1484:** fixes trochoid endpoint calculation "always zeroing out" in `TrochoidStateSpace`, the wind-aware Dubins space. Avoid that state space on 2.0.2 until a release includes the fix.

**CloudCompare v2.14.beta3:** early beta. Adds a new Cut Pursuit Partition tool (#2448), TreeIso and Draco in the pixi build, and many UI/macOS fixes.

**No new release since the 11-02 / 11-04 checks (verified 2026-11-09):**
- PDAL 2.10.2 and python-pdal 3.5.5. PDAL had only docs/CI merges this week, such as `readers.stac` docs for Collections (#5169).
- laspy 2.7.0, lazrs 0.8.2, Open3D 0.20.0, OMPL 2.0.2
- PX4 v1.18.0-rc1, ArduPilot Copter/Plane 4.7.2
- gsplat 1.5.3, nerfstudio 1.1.5, COLMAP/pycolmap 4.2.1, GLOMAP 1.2.0
- LichtFeld-Studio v0.5.4.2, SuperSplat v3.7.0, splat-transform v3.10.3, Spark v2.4.0
- ODM v3.6.2, PotreeConverter 2.1.5, GDAL 3.13.3, py4dgeo 1.2.1
- lidR 4.3.3 (CRAN), whitebox 2.3.6, whitebox-workflows 2.0.6
- CesiumJS 1.147 and 3DTilesRendererJS v0.5.4 (already in the 11-04 addendum)

**LidarBC:** no new LidarBC/GeoBC release dated Nov 2–9 turned up in a web search. The latest coverage figure I found is still the September 2026 bulletin (211,974 km², via canquery.com, 2026-10-25).

**Action items for Lucas's own code:**
1. If flypath or the change pipeline calls `pose_prior_mapper` with Mini 5 Pro GPS, set `prior_position_loss_scale` explicitly, so the COLMAP #4936 default change can't silently change results between versions.
2. Add Eq. 7 from item 1 as a LiDAR density estimator driven by DEM-derived AGL.
3. Add a "nadir + ±30° oblique" preset (item 2).
4. Adopt the stable-area NMAD → LoD95 change mask (item 3).

---

## Repo copy
A copy of this digest belongs at `docs/research/2026-11-09-lidar-aviation-digest.md` in `docs/research` in this repository. Nothing was posted or emailed.
