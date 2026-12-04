# LiDAR + Aviation + Gaussian Splatting Digest: 2026-11-02

**For:** Lucas Crawford / Terrably Runed (LidarBC ~1 m DEM flight-planning apps; DJI Mini 5 Pro; Kaslo, BC)
**Coverage window:** 2026-10-26 to 2026-11-02. **Extended to mid-October** for three items that appeared after the 10-31 digest's sweep but were dated earlier: the UBC MCTS planner (arXiv 2610.25804, 2026-10-19 UTC), the Schulte et al. virtual-survey pipeline (published 2026-10-20), and the MICCO dataset (2026-10-21). Everything else is dated Oct 25 to Nov 1, 2026.
**Generated:** Mon 2026-11-02 ~09:30 MST (America/Vancouver, UTC-7). Where a time is given below it is converted from UTC to MST.
**Dedup:** I checked against `2026-10-31-lidar-aviation-digest.md`, `papers.csv` (27 rows), `2026-11-01-3dgs-capture-settings-forum-survey.md` and `2026-11-01-mini5pro-12mp-stills-capture-plan.md`. None of the items below appear in those files.

## How this was checked
- **Discovery:**
  - arXiv API (https) and `/list/{cs.RO,cs.CV,eess.SY,cs.GR}/pastweek`
  - OpenAlex (journals since 2026-10-24)
  - DataCite/Zenodo
  - GitHub Releases API, PyPI JSON and CRAN for tools
- **DOIs and URLs:** every DOI below was resolved through `https://doi.org/` (HTTP 302 to the publisher or arXiv). Every GitHub, Hugging Face and repository URL returned HTTP 200 on 2026-11-02.
- **Numbers:** every number is quoted from the paper's full text or abstract, or from the repo README/PR named next to it. I have not added or tuned any setting myself. Anything I could not verify is marked as such.

---

## Section A: LiDAR / DEM flight planning

### 1. Adaptive Long-Range UAV Flight Planning Using Monte Carlo Search Trees
**Authors and year:** Chi Keng Dong, Justin Kernot, Dominic Liao-McPherson (UBC Mechanical Engineering, Vancouver), 2026.
**Venue:** Journal of Guidance, Control, and Dynamics (AIAA). Preprint on arXiv, submitted 2026-10-19 UTC.
**Link and DOI:**
- DOI: https://doi.org/10.2514/1.G010042
- Open-access preprint: https://arxiv.org/abs/2610.25804 (DOI 10.48550/arXiv.2610.25804)

**Summary:** The planner frames long-range fixed-wing flight as an MDP solved with Monte Carlo tree search. It folds in:
- 4-DOF kinematics and an energy model
- forecast wind
- a minimum terrain-altitude margin
- time-varying cylindrical no-fly zones

It also supports closed-loop replanning that reuses the tree. The main case study is a Surrey Memorial to Squamish General medical-delivery route on the BC provincial DEM (ref. [64], GeoBC "Elevation and Relief Mapping Data"), with no-fly cylinders around YVR (6 km radius) and Vancouver Harbour (3 km). It is compared against GA, PSO and BIT*.

**Table 3 results:**

| Planner | Wind case | Path length | Planning runtime | Energy remaining |
|---|---|---|---|---|
| MCTS | 1 | 77,765 m | 817.7 s | 80.7 % |
| MCTS | 2 | 68,336 m | 900.7 s | 82.3 % |
| GA | 1 / 2 | — | 1811.6 / 1928.7 s | 74.8 / 74.9 % |
| PSO | 1 / 2 | — | 1802.5 s | 79.6 / 75.9 % |
| BIT* | 1 / 2 | 64,612 / 64,656 m | 102.2 s | 74.6 / 75.0 % |

GA and PSO ran into the 30-minute budget. BIT* produced a near-geodesic path that ignores wind and climb cost.

**Why it matters for BC LiDAR flight-planning apps:**
- It is a Vancouver lab working on the same BC elevation data family Lucas uses, in coastal-mountain terrain.
- It shows that adding wind and energy cost to a terrain-clearance planner changes the answer. The shortest-path planner (BIT*) used the most energy.
- That is the argument for a "wind-aware" mode in a mountain flight planner.

**Implementation note:**
- The paper's MATLAB 2024a implementation was not released, and I found no code link.
- To reproduce the idea:
  - Rasterise the LidarBC DEM to a clearance surface (DEM + margin).
  - Use it as a hard constraint in an MCTS rollout, with a per-edge energy cost from headwind and climb.
  - Benchmark against OMPL BIT* (OMPL 2.0.2, covered 10-31) on the same graph, so the energy-vs-length trade-off can be reproduced on a Kaslo corridor.
- The aircraft is a 3.5 m-wingspan fixed-wing with ~2.5 h endurance, not a Mini 5 Pro. Treat the energy model as structure only, not as parameters.

### 2. Simulating virtual UAV surveys for benchmarking image-based 3D reconstruction methods: a comprehensive pipeline (dataset + code)
**Authors and year:** F. Schulte, B. Maier, M. Ohlrogge, L. Winiwarter, 2026.
**Venue:** University of Innsbruck research-data repository, v1.0.0, published 2026-10-20, CC BY 4.0, 8.2 GB.
**Link and DOI:**
- DOI: https://doi.org/10.48323/405h4-k4n40 (resolves to https://researchdata.uibk.ac.at/records/8b3ca-bja52; version DOI 10.48323/8b3ca-bja52)

**Summary:** This is an end-to-end pipeline:
- `mission_planning.py` builds terrain-following missions from a DSM (`dsm.txt`, `dsm_vege_1m.txt`).
- Blender 5.0 renders the virtual survey images.
- Reconstruction runs in Metashape 2.3.1 (SfM/MVS), Nerfstudio nerfacto 1.1.5, and Jawset Postshot 1.0.110 (3DGS).
- Point clouds are exported via splat-transform 1.10.2 / 3DGS-to-PC2.
- Accuracy, completeness and inlier ratio are scored in CloudCompare 2.13.2 (C2C/C2M) against the known ground truth.

It ships two scenes, a high-alpine rock glacier and a forest.

**Why it matters for BC LiDAR flight-planning apps:**
- It closes the loop Lucas needs: plan a terrain-following flight on a 1 m DSM, simulate the imagery, reconstruct, and measure the error against truth.
- He could rank flight-plan parameters (AGL, overlap, oblique angle) offline, using LidarBC tiles of Kaslo-like slopes, before spending batteries.

**Implementation note:**
- Swap in a LidarBC DSM/DEM converted to the same ASCII grid format.
- The pipeline runs on Windows + WSL. Metashape and Postshot need licences, so for a free stack, substitute COLMAP 4.2.x + gsplat 1.5.3 (both covered 10-31).
- I could not locate the companion "Schulte et al., 2026" paper. A related ISPRS Archives paper (10.5194/isprs-archives-xlix-b2-2026-1371-2026) appeared in search, but I did not verify it.

---

## Section B: 3DGS / photogrammetric capture (4 items)

### 3. Structural Observability Determines When UAV-Based SfM Approximates LiDAR in Forests
**Authors and year:** F. Morsdorf, M. Marty, A. Bornand, M. C. Schuman, D. Kükenbrink, 2026.
**Venue:** EGUsphere preprint, discussion started 2026-10-29, CC BY 4.0.
**Link and DOI:**
- DOI: https://doi.org/10.5194/egusphere-2026-6343
- PDF: https://egusphere.copernicus.org/preprints/2026/egusphere-2026-6343/egusphere-2026-6343.pdf

**Summary:** The study compares DJI Mavic 3M 20 MP SfM (Metashape 2.2.0) against UAV LiDAR (Matrice 600, 60 m AGL, 3.1 m/s) on three Swiss forest plots, leaf-on and leaf-off. It tests two SfM designs:
- **"Standard":** a nadir double grid at 100 m above take-off, ~100 images.
- **"High":** two double grids rotated 45° with an "oblique viewing angle of 70°" (quoted as written) from 80 m, ~420–448 images.

Both designs used 95 % forward / 90 % side nominal overlap, with no terrain following.

Results:
- **Canopy-height bias**, leaf-off deciduous plot FP5: about −4.9 m (Standard) vs about −2.2 m (High).
- **Tree recall:**

  | Plot | SfM Standard | SfM High | ULS |
  |---|---|---|---|
  | FP5 | 0.58 | 0.86 | 0.96 |
  | FP10 | — | 0.27 | 0.86 |
  | FP8 | — | 0.36 | 0.65 |

- **Ground visibility:** ULS kept >80 % of the ground observable even leaf-on. Multi-angle imagery "cannot compensate for the absence of optical access".

**Why it matters for BC LiDAR flight-planning apps:**
- This is hard evidence for a hybrid approach: around Kaslo's conifer slopes, use LidarBC for ground and terrain, and use drone imagery/3DGS for canopy and surface appearance.
- It also says what a planner's "oblique crosshatch" preset buys: roughly 4× the images for a large recall gain where canopy gaps exist.

**Implementation note:**
- Expose a "multi-angle double-grid, 45° rotated" preset. Warn users that effective overlap at canopy height is lower than nominal. The authors flag this explicitly, and they flew without terrain following.
- Don't present SfM/3DGS-derived ground under closed conifer canopy as terrain. Keep the LidarBC DEM as the authoritative ground.
- The data and MATLAB scripts are available on request, and the authors plan public archiving.

### 4. Metric Scale for Insta360 Structure-from-Motion from the Camera's Embedded IMU
**Authors and year:** D. Cuttini, D. Di Tommaso, A. Antoniacomi, L. Simonetti, 2026.
**Venue:** arXiv preprint, v1 2026-10-26, v2 2026-10-27 UTC.
**Link and DOI:**
- arXiv: https://arxiv.org/abs/2610.35554 (DOI 10.48550/arXiv.2610.35554)
- Code: https://github.com/OVR-Platform/imu-metric-scale
- Dataset: https://huggingface.co/datasets/OverTheReality/OverMaps360_50

**Summary:**
- The method recovers metric scale, gravity and the camera-IMU rotation for a COLMAP-format 360° SfM model from the Insta360 X5/X6's embedded 1000 Hz IMU, read via Gyroflow's `telemetry-parser`.
- The standard shared-gravity/bias formulation overestimates scale by 3.4 %. Estimating each contiguous segment independently and averaging removes that bias.
- On nine surveys with a co-mounted LiDAR, the inertial scale deviates by 0.81 % MAE, vs 1.94 % for smartphone-based scale.

**Why it matters for BC LiDAR flight-planning apps:**
- Lucas plans GoPro Max street-level capture fused with 1 m BC LiDAR.
- A sensor-only metric-scale estimate gives an independent check before he registers 360° SfM/splats to LidarBC, and catches scale blunders that ICP to LiDAR can hide.

**Implementation note:**
- Usage from the README: `python -m imuscale.scale --sparse model/sparse/0 --imu recording.insv --period 0.1 --out scale.json`, where `--period` is seconds per frame index (0.1 for 10 fps extraction).
- The code is Insta360 `.insv`-specific. telemetry-parser's README lists "GoPro (HERO 5 and later)" but doesn't name the Max, so GoPro Max support is unverified. Test on one Max file before relying on it.
- The repo shows no licence (GitHub API licence = none).

### 5. BoundedGS: Memory-Efficient High-Resolution Training for 3D Gaussian Splatting
**Authors and year:** Xiaobin Deng, Changyu Diao, Min Li, Duanqing Xu, 2026.
**Venue:** arXiv preprint, 2026-10-25 UTC.
**Link and DOI:**
- arXiv: https://arxiv.org/abs/2610.34233 (DOI 10.48550/arXiv.2610.34233)
- Code: https://github.com/XiaoBin2001/BoundedGS

**Summary:**
- BoundedGS keeps the rendering working set at 1.073–1.077 GiB from 1K up to 16K resolution at ~6M Gaussians.
- On five 5K outdoor scenes, peak memory drops from 9.97 to 1.76 GiB (82.3 % less), and training time goes from 36.7 to 33.9 min.

**Why it matters for BC LiDAR flight-planning apps:**
- Mini 5 Pro 50 MP frames are normally downscaled to fit GPU memory.
- This lets him train closer to native resolution on a modest or cloud GPU, which matters for fine detail like roofs and powerlines in a Kaslo splat.

**Implementation note:**
- Run BoundedGS on one 5K-class Kaslo subset against your gsplat 1.5.3 baseline at the same image scale, and log peak VRAM and PSNR.
- The repo was created 2026-10-25 and is new and untested. Pin a commit.

### 6. PrinGS: Privacy Preservation in Gaussian Splatting
**Authors and year:** G. Behera, A. Raundhal, A. Panda, S. Balina, G. Shroff, P. Kumaraguru, 2026.
**Venue:** arXiv preprint, v2 2026-10-29 UTC. Accepted to ICVGIP 2026.
**Link and DOI:**
- arXiv: https://arxiv.org/abs/2610.36168 (DOI 10.48550/arXiv.2610.36168)
- Project page: https://privacypreserving3dgs.github.io/

**Summary:**
- PrinGS anonymises faces and text in an already-trained 3DGS scene from a single reference view in under 1 s, and adds a privacy-by-design training variant.
- Reported results: face-similarity match (FSM) 9.79 % at a face-detection rate (FDR) of 39.47 %, and OCR character error rate 1.00 on text.

**Why it matters for BC LiDAR flight-planning apps:**
- Lucas's splat plans include privacy blurring (faces, plates, signs) for street-view and town captures.
- Blurring inside the splat after training avoids missed blurs in individual images leaking through view synthesis.

**Implementation note:**
- **No code yet:** `github.com/privacypreserving3dgs/PrinGS` contains only a README (repo size 0).
- For now, keep image-level blurring before training as the baseline, and watch this repo.

---

## Also noted (lower priority, verified links)

**Planning and LiDAR (A):**
- **AFSACPSO UAV path-planning benchmark results and continuous-clearance diagnostics.** V.-A. Ngo, T.-H. Nguyen, D.-T. Nguyen. Zenodo, 2026-10-30. https://doi.org/10.5281/zenodo.23788510
  - Supports a paper accepted in *Swarm and Evolutionary Computation*.
  - The record reports continuous terrain-clearance checks separately from the sampled penalty, and its saved paths contain observed clearance violations (the Scenario 4 goal sits below the 8-unit margin).
  - Lesson: waypoint-sampled clearance penalties can hide violations between samples. This reinforces the interval certifier from the 10-31 digest. The Zenodo API returned errors today, so I read the record's description only.
- **MICCO wind-aware 3D UAV path planning data and code.** Y. He, X. Hu, S. Luo, X. Zhang. Zenodo, 2026-10-21 (mid-Oct extension). https://doi.org/10.5281/zenodo.23528921
  - MIT licence. Synthetic terrain + WindNinja wind inputs, so a template for feeding WindNinja fields into a DEM planner.
- **Optimal Path Planning with Localization constraints.** C. Mundane, M. Mishra, P. B. Sujit. arXiv 2026-10-29. https://arxiv.org/abs/2610.40429
  - A*-based planner with localisation constraints. Possibly relevant to GNSS-degraded valleys.
- **RAVEN: unified active SLAM for aerial robots under localization uncertainty.** X. Chen, Y. Zhang, C. Jiang, S. Shen. arXiv 2026-10-27. https://arxiv.org/abs/2610.37111
- **AirPlayground: Benchmarking Aerial Navigation across Diverse Reconstructed Environments.** R. Zhang et al. arXiv 2026-10-21. https://arxiv.org/abs/2610.29699
  - 3DGS-reconstructed environments for aerial navigation testing.
- **Unmanned aerial vehicle data acquisition methodology and assessment of photogrammetric products for telecommunication mast inventory.** P. Zachar, P. Banat, M. Pilarska, A. Kopyt, K. Bakuła. Reports on Geodesy and Geoinformatics, 2026-10-28. https://doi.org/10.2478/rgg-2026-0010
  - DIM vs TLS: mean ≤2 cm, SD ≤1.8 cm.

**3DGS (B):**
- **Birth-Death Structural Learning for 3D Gaussian Splatting.** Q. Tran Hong, L. Nguyen-Chi, B. T. Nguyen. arXiv 2026-10-25. https://arxiv.org/abs/2610.34344
  - Code: https://github.com/quanth238/birth-death-3dgs. The repo implements the Vanilla-3DGS adaptation with `--first_variation_birth_threshold` (README default τ = 1e-7) and needs CUDA 12.8, Python 3.11 and PyTorch 2.11.0. Licence NOASSERTION.
  - Biggest gains under tight Gaussian budgets.
- **ACD-GS: Asymmetric Curvature-aware Densification.** H. Zhong et al. arXiv 2026-10-29. https://arxiv.org/abs/2610.39399
  - Code: https://github.com/waveviewer/ACD-GS. About 60 % fewer Gaussians and less storage at competitive fidelity (abstract).
- **ParetoGS: continuous-budget 3DGS.** Same group as BoundedGS. arXiv 2026-10-25. https://arxiv.org/abs/2610.34235
  - Mean additional state drops from 390.0 to 85.7 MB. Useful for LOD streaming.
- **Cross-site evaluation of mobile-web 3D Gaussian Splatting for architectural heritage dissemination.** Y. Jia, Q. Zhu, B. Liu, J. Luo. *npj Heritage Science*, 2026-11-01, OA. https://doi.org/10.1038/s40494-026-03085-3
  - UAV-acquired site: 709 → 33.4 MB. 360° indoor site: 1024 → 46.8 MB.
  - 3DGS beat textured meshes on PSNR, SSIM and LPIPS. I read the abstract only; the full methods and tooling were not in the fetched HTML.
- **High-performance hierarchical rendering and parallel sorting for large-scale 3DGS via WebGPU.** *Pattern Recognition Letters*, 2026-10-30. https://doi.org/10.1016/j.patrec.2026.10.028
  - Paywalled, title only. Relevant to the web viewer.
- **GOFish: Full Field-of-View Gaussian Splatting and Mesh Extraction.** A. Tu et al. arXiv 2026-10-27. https://arxiv.org/abs/2610.37818
  - Fisheye/full-FOV, relevant to 360° GoPro Max frames.

---

## New tools/libraries worth tracking (verified release versions and dates)

| Tool | Version | Release date (MST, America/Vancouver) | What's relevant | Source |
|---|---|---|---|---|
| **hotosm/drone-tm** | 2026.11.0 | 2026-10-29 08:22 | (see below) | https://github.com/hotosm/drone-tm/pull/872 |
| **LichtFeld-Studio** | v0.5.4.2 | 2026-11-01 02:16 | (see below) | GitHub Releases, MrNeRF/LichtFeld-Studio |
| **PlayCanvas SuperSplat** | v3.7.0 / v3.6.0 | 2026-10-26 / 2026-10-21 (UTC dates) | (see below) | GitHub Releases, playcanvas/supersplat |
| **Spark (sparkjsdev/spark)** | v2.4.0 | 2026-10-19 21:13 | (see below) | GitHub Releases |

**drone-tm 2026.11.0:**
- **PR #872** (merged 2026-10-29 04:46): "fix: correct axis order in DEM elevation sampling". The old code hard-swapped transform output, which is only right for geographic-CRS DEMs. On **projected-CRS DEMs such as UTM or BC Albers LidarBC tiles**, points were sampled at the wrong pixel or fell outside the raster and **silently got elevation 0**. The fix calls `SetAxisMappingStrategy(OAMS_TRADITIONAL_GIS_ORDER)`.
- The release also adds a tempfile for flightplan output (#868), project cloning, a scale bar and an Esri basemap.

**LichtFeld-Studio v0.5.4.2:**
- Security update rejecting compromised eMudhra CAs.
- POPSpa post-training sparsification.
- CLI `--cropbox x0,y0,z0,x1,y1,z1` (with `--cropbox-loss-weight 0`).
- MRNF error-guided growth at the splat cap.
- A prompt to enable undistortion/GUT for distorted cameras.
- Earlier releases: v0.5.4.1 (Oct 18 UTC) and v0.5.4 (Oct 9 UTC).

**SuperSplat:**
- v3.7.0: editor API, WebMCP tools, radial sorting.
- v3.6.0: 2-point vertical alignment in the orient tool, splat-transform 3.10.2, SH band export.

**Spark v2.4.0:**
- SPZ v4 read support.
- FetchSource paged loading.
- flate2 compression (~50 % faster per the release notes).
- SH clamping fix.

**New code repos (no tagged releases):**
- OVR-Platform/imu-metric-scale (pushed 2026-10-27 UTC)
- XiaoBin2001/BoundedGS (created 2026-10-25 UTC)
- quanth238/birth-death-3dgs (pushed 2026-10-23 UTC)
- waveviewer/ACD-GS (pushed 2026-10-31 UTC)

**No new release since the 10-31 digest:**
- PDAL 2.10.2, python-pdal 3.5.5, laspy 2.7.0
- Open3D 0.20.0, OMPL 2.0.2, PX4 v1.18.0-rc1
- COLMAP/pycolmap 4.2.1, gsplat 1.5.3, nerfstudio 1.1.5
- CloudCompare v2.14.beta2, ODM v3.6.2
- lidR 4.3.3 (CRAN), whitebox 2.3.6, whitebox-workflows 2.0.6
- ArduPilot 4.7.2 (already covered)

**Action item for Lucas's own code:** if any flypath/planner code samples LidarBC rasters with GDAL/OSR `TransformPoint`, check the axis-mapping strategy. That is the same bug class as drone-tm #718/#872.

---

## Top 3 for library pull (full text)
1. **Dong, Kernot & Liao-McPherson 2026, JGCD.** https://doi.org/10.2514/1.G010042
   - The OA preprint is https://arxiv.org/abs/2610.25804. Pull the AIAA version-of-record for any changes to the energy model and wind tables.
2. **Morsdorf et al. 2026, EGUsphere.** https://doi.org/10.5194/egusphere-2026-6343
   - OA PDF linked above. Worth a full read for the acquisition design and the ground-visibility analysis.
3. **The Swarm and Evolutionary Computation article behind the AFSACPSO dataset.** Dataset: https://doi.org/10.5281/zenodo.23788510
   - The article's DOI is not yet known: DataCite lists only a version relation (10.5281/zenodo.23788511), so the library bot needs to search SWEVO for it.
   - Alternate: the Schulte et al. 2026 companion paper to https://doi.org/10.48323/405h4-k4n40, if it is published.

## Repo copy
A copy of this digest belongs at `docs/research/2026-11-02-lidar-aviation-digest.md` in `docs/research` in this repository. Nothing was posted or emailed.

---

## Full-text status (UBC library bot, Nov 2, 2026)

- **Dong, Kernot & Liao-McPherson (JGCD 2026), 10.2514/1.G010042:** the authors' accepted manuscript is saved as `arXiv_2610.25804.pdf` (31 pages). The AIAA version of record isn't available through UBC (OpenAthens access to AIAA ARC is restricted). Cite the AIAA DOI.
- **Morsdorf et al. (EGUsphere 2026), 10.5194/egusphere-2026-6343:** full PDF saved (35 pages, CC BY 4.0).
- **The AFSACPSO article (Ngo, Nguyen & Nguyen, "Soft Actor-Critic with Attractor-Field PSO Parameter Adaptation for UAV Path Planning"):** listed as accepted in *Swarm and Evolutionary Computation* but not yet published, with no DOI registered. The Schulte et al. fallback, "Best-practice UAV data acquisition for NeRF and 3DGS", is also unpublished. Check again in a later digest.
