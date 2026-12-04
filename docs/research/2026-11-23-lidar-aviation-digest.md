# LiDAR + Aviation + Gaussian Splatting Digest: 2026-11-23

**For:** Lucas "Luke" Crawford / Terrably Runed (LidarBC ~1 m bare-earth DEM flight-planning apps; DJI Mini 5 Pro around Kaslo, BC; multi-epoch COLMAP + gsplat construction monitoring; GoPro Max 360 walks; CesiumJS viewer in flypath)
**Coverage window:** 2026-11-16 to 2026-11-23. The arXiv `pastweek` listings covered the Tue Nov 17 to Mon Nov 23 announcements; Mon Nov 16 was covered by the 11-16 sweep.
**Generated:** Mon 2026-11-23, about 09:20 to 10:30 MST (UTC-7). Every time below is MST, converted from UTC where the source gave UTC.
**Updated Nov 23 with UBC full texts:** Mon 2026-11-23, about 10:40 MST (UTC-7). Lim, Gao (TAF-CSF) and Guo (*Information Fusion* 105007) were re-read from the PDFs in `requests/2026-11-23-digest/` (via `pdftotext`). Those licensed copies are for Luke's personal use and were not copied into the flypath repo.
**Scope note:** this is research only. Nothing was posted, emailed, pushed or changed outside this folder, apart from the leads file edit described at the end.

**Last week's run:** the scheduled 2026-11-16 run was marked **failed**, but its output exists: `2026-11-16-lidar-aviation-digest.md` (Top 3: Yan et al. Applied Geomatics review, CityGS-MVS, 3DGS-Matcher) plus `pulls-2026-11-16.md`. That digest was used for dedup below. Nothing from it is repeated here except clearly marked follow-ups.

**Overall ranking (practical relevance):** 1 AGL vs AMSL UAV LiDAR in mountains · 2 Photo relocalization against a 360 walk (MultiSet lead vs the open COLMAP/hloc route) · 3 visloc-rs (lead) · 4 TAF-CSF mountain ground filtering · 5 Power lines in ALS point clouds (PowLiDFR) · 6 AGE-Capture (3DGS-oriented active capture) · 7 AELF terrain-aware 2.5D exploration · 8 PennyGS (fast 3DGS on consumer GPUs).
The week was moderately thin for terrain-aware *planning* papers. Most new planners were metaheuristic variants with synthetic terrain. The strongest new material was on acquisition and LiDAR processing (items 1, 4 and 5) and Luke's two leads (items 2 and 3).

## How this was checked
- **Discovery:**
  - arXiv API, `submittedDate:[202611160000 TO 202611240000]`, 12 topic queries, 22 hits. The API index looked incomplete, so I also used the full `/list/{cs.RO,cs.CV,eess.SY,cs.GR,eess.IV,physics.geo-ph,eess.SP,cs.AI}/pastweek` pages (3,009 entries), keyword-filtered to 143 titles. I read the abstracts of about 35 of them.
  - Crossref, `from-created-date:2026-11-16, until-created-date:2026-11-23`, 20 topic queries. Several queries hit HTTP 429 and were retried; 5 still failed on the second pass. Abstracts came from Crossref, OpenAlex or the publisher page.
  - GitHub Releases API and the merged-PR search, PyPI JSON, and CRAN (crandb) for tools.
  - X connector (`get_posts_by_ids`) for Luke's two posts. I downloaded the MultiSet demo video and looked at frames every 2 s.
- **DOIs and URLs:** every DOI below returned HTTP 302 from doi.org on 2026-11-23 (`work/scan-1123/doi_check.txt`). Every GitHub, arXiv, MultiSet, COLMAP-docs and Springer URL returned HTTP 200 (`work/scan-1123/url_check.txt`). MDPI's landing page returned 403 to curl (bot block), but its DOI resolves and Crossref has the full abstract.
- **Numbers:** for Lim, Gao (TAF-CSF) and Guo (*Information Fusion* 105007), every number below was checked against the UBC full-text PDFs in `requests/2026-11-23-digest/` with `pdftotext` on 2026-11-23. All other numbers are quoted from the abstract, the arXiv HTML full text, the README/release notes, or the vendor page named beside it. Where I only had an abstract, I say so. I have not added or tuned any setting.
- **Dedup:** checked against every `*.md`/`*.csv` in this folder (outside `work/`) by arXiv ID (208 seen), DOI (245 seen), GitHub repo (90 seen) and title keyword. Earlier mentions: COLMAP's LoMa features (10-31 digest, 11-01 forum survey). visloc-rs, MultiSet, hloc and FlexGlue appear nowhere except the leads file.
- **Working files:** `work/scan-1123/` (new folder; nothing existing was modified).

---

## Top 3 for full-text pull
All three were obtained as full text via UBC OpenAthens on 2026-11-23 and are filed in `requests/2026-11-23-digest/`. The updates are folded into item 1, item 4 and Also noted (Guo). Planned flight altitudes and the terrain-follow source DEM are still not stated in Lim.
1. **Lim, Park, Kim & Koo 2026, "Evaluating Vertical Positional Accuracy and Point Cloud Quality of UAV LiDAR According to Positioning and Flight Altitude Control Modes in Mountainous Terrain"**, *J. Korean Soc. Surveying, Geodesy, Photogrammetry and Cartography* 44(5):733–740. https://doi.org/10.7848/ksgpc.2026.44.5.733 (resolves to DBpia). **Pulled.** Densities, vertical RMSE and setup are now from Tables 2–4 of the PDF.
2. **Gao, Ning, Sun, Shi, Wang, Liu & Kong 2026, "TAF-CSF: a Terrain-Driven Parameter-Adaptive Method for Airborne LiDAR Ground Filtering in Complex Mountainous Areas"**, *PFG* (Springer, published 23 Nov 2026). https://doi.org/10.1007/s41064-026-00430-w. **Pulled.** Method, representative-unit vs held-out scores, external validation and the (absent) code statement are in item 4.
3. **Guo, Shi, Qi, Tan, Li & Tang 2026, "Multi-Source Fusion for Low-Altitude Flight Safety: A Reusable 3D Representation of Environmental Risk Factors"**, *Information Fusion* 105007. https://doi.org/10.1016/j.inffus.2026.105007. **Pulled.** Useful as a risk-layer idea, but not a drop-in for DEM-based planning, so it is under Also noted rather than in the ranked eight.

(Items 2, 3, 5, 6, 7 and 8 are open access on arXiv or GitHub, so they needed no library pull.)

---

## 1. AGL (terrain-following) vs AMSL flight for UAV LiDAR in mountainous terrain ★ Top 3
- **Lim T.H., Park T.S., Kim J.M., Koo H. (2026).** "Evaluating Vertical Positional Accuracy and Point Cloud Quality of UAV LiDAR According to Positioning and Flight Altitude Control Modes in Mountainous Terrain." *Journal of the Korean Society of Surveying, Geodesy, Photogrammetry and Cartography* 44(5):733–740. The issue date is 2026-10-31; the DOI was registered 2026-11-16 19:36 MST. **Read: full text (UBC OpenAthens / DBpia, 8 pp., 2026-11-23).** Setup, from the PDF: DJI Matrice 300 RTK with a Zenmuse L2, processed in DJI Terra, over a mountain site in Hanam-si, Gyeonggi-do, of 380,848 m² (about 38 ha; site elevation 68–172 m); 7 GCPs and 3 held-out CPs (10 points total, from network RTK and second-class levelling). Planned AGL/AMSL altitudes in metres, and the source DEM used for terrain following, are not stated anywhere in the text or in Tables 1–4. Only three CPs; the authors say RTK gave no consistent accuracy gain over standalone GNSS in this experiment.
- **Summary:** Four flight scenarios crossed RTK vs standalone GNSS with constant-AMSL vs terrain-following AGL; altitude-control mode mattered more than positioning mode. AGL mean density was 1,232 pts/m² (RTK) and 1,348 pts/m² (GNSS) versus 411 and 416 under AMSL — 3.0× and 3.24× (Table 2); the abstract's "more than three times" holds cleanly for GNSS and is essentially 3× for RTK (1,232/411 = 2.997). Nonconforming grid share (cells below the CH/T 8024-2011 density standard) fell from 3.19–3.29% (AMSL) to 0.58–0.63% (AGL). Independent CP vertical RMSE was lower under AGL within each positioning mode (Table 3): RTK 0.0306 m vs 0.0344 m, GNSS 0.0163 m vs 0.0281 m, so the "lower vertical error" summary still holds, with a larger relative gain in steep/complex terrain (Group A, Table 4: 0.0259 / 0.0236 m vs 0.0478 / 0.0420 m) than in gentle/open terrain (Group B: 0.0351 / 0.0355 m vs 0.0552 / 0.0509 m). GNSS/AGL, not RTK/AGL, had the lowest CP RMSE (0.0163 m).
- **Why it matters for BC LiDAR flight-planning apps:** this is direct evidence for the core feature of a LidarBC-DEM planner: keep a constant height above ground instead of a constant altitude. The benefit held with or without RTK, which matters for a no-RTK Mini 5 Pro and for any LiDAR-payload preset.
- **Link / DOI:** https://doi.org/10.7848/ksgpc.2026.44.5.733
- **Implementation note:** In flypath, make AGL the default altitude mode. Sample the LidarBC 1 m DEM along each leg and densify waypoints wherever the DEM changes by more than a set tolerance between them, then show the AMSL alternative's AGL range per leg as a warning. Do not hard-code the 3× density or centimetre-level RMSE figures as planner defaults: they come from an L2 on an M300, rest on only three CPs, and the paper never states the planned heights. The Mini 5 Pro case is the no-RTK part of the result, not those density numbers.

## 2. Relocalizing Kaslo progress photos against one 360 walk: MultiSet AI (lead) vs the open COLMAP/hloc route
**Lead (Luke, 2026-11-22):** X post by Shadnam Khan (@ShadnamK, "Building @multiset_ai"), 2026-11-22 09:00 MST, https://x.com/ShadnamK/status/2124533372345372944. Post text: "A phone photo taken anywhere in this field lands back where the phone stood, with a confidence score on each. One 360 walk mapped the place, and all 34 photos found their spot in it."
- **Video, reviewed as frames from the 17.5 s clip:** the overlays read "pose found · confidence 0.928" and "pose found · confidence 0.902", with the captions "One 360 walk mapped all of it" and "Every photo, back where it was taken". **The video shows no positional accuracy figure.** The 34/34 count comes from the post text only.

**MultiSet's own primary pages (read 2026-11-23):**
- **360 to VPS** (https://multiset.ai/360-to-vps):
  - Accepts raw 360 video or equirectangular MP4. Insta360 X4/X5 are native; "any camera that writes a standard equirectangular MP4" also works.
  - Recording guidance: outdoor 8K at 30 FPS; indoor 5.7K at 60 FPS.
  - Capture method: one slow loop with the camera held above head height.
  - Claims "Sub-5 cm median localization accuracy"; cloud localization takes 1.5–2.5 s for a single frame and 2.7–3.5 s multi-frame, and about 52 ms on-device. These are **vendor claims, not independently verified**.
  - The getting-started docs (https://docs.multiset.ai/quick-access/getting-started) name GoPro Max 2, DJI Osmo 360, Insta360 X3 and Ricoh Theta among equirect-MP4 cameras. The **original GoPro Max is not named**, so export an equirect MP4 first.
- **API:** a REST call to `POST /v1/vps/map/query-form` returns `poseFound`, position, rotation quaternion and `confidence` (https://multiset.ai/developers).
  - Optional `geoHint` takes "lat,lon,alt" with **ellipsoidal** height, plus `hintRadius` (5–100 m, default 25 m). The hints are a **hard filter**: a wrong hint returns `poseFound: false`.
  - `convertToGeoCoordinates` returns WGS 84 output, but only for maps georeferenced in their portal (https://docs.multiset.ai/fundamentals/localization).
  - An equirect query (REST-only) accepts a 2:1 panorama 2048–16384 px wide without intrinsics (https://docs.multiset.ai/fundamentals/localization/equirect-query).
- **Pricing** (https://multiset.ai/pricing):
  - Free tier: 5 active maps, 1,000 API calls (lifetime), ~11,613 m² cumulative map area, 300 s of 360 processing.
  - Lite: $99/month ($79/month billed yearly).
  - Plus: $249/month ($199/month billed yearly).
  - Self-serve plans run on MultiSet Cloud only; on-device, private-cloud and on-prem are Enterprise.
  - Reselling or white-labelling needs a partner agreement.
- **Fit:** a hosted SaaS. It is fast to try for a one-site demo (the free tier allows up to ~11,613 m² of cumulative map area). But the map lives in their cloud, accuracy can't be independently checked, and the map frame is theirs unless you georeference it in the portal.

**Open-source route (verified sources):**
- **hloc**: Sarlin P.-E., Cadena C., Siegwart R., Dymczyk M., "From Coarse to Fine: Robust Hierarchical Localization at Large Scale", CVPR 2019, https://doi.org/10.1109/CVPR.2019.01300 (arXiv 1812.03506). Toolbox: https://github.com/cvg/Hierarchical-Localization (Apache-2.0; last tag v1.4 2023-07-20, still pushed 2026-11-22).
  - Pipeline per the README: global retrieval (NetVLAD, AP-GeM, OpenIBL, MegaLoc) → local features (SuperPoint, DISK, SIFT, …) → matching (SuperGlue, LightGlue, NN) → reference SfM model → per-query localization.
  - Each localization run writes a log with the selected database images, matches and **RANSAC inliers per query**. That is the open equivalent of MultiSet's per-photo confidence.
  - Licence: the SuperGlue weights are "ACADEMIC OR NON-PROFIT ORGANIZATION NONCOMMERCIAL RESEARCH USE ONLY" (Magic Leap LICENSE), which is acceptable under Luke's policy. LightGlue code is Apache-2.0.
- **COLMAP itself**: Schönberger J. L., Frahm J.-M., "Structure-from-Motion Revisited", CVPR 2016, https://doi.org/10.1109/CVPR.2016.445. The COLMAP FAQ (https://colmap.github.io/faq.html) documents both steps:
  - **"Register/localize new images into an existing reconstruction"**: `feature_extractor --image_list_path` → `vocab_tree_matcher --VocabTreeMatching.match_list_path` → `image_registrator` → optional `bundle_adjuster`.
  - **Geo-registration**: `model_aligner` with ≥3 reference camera centres (GPS → ECEF/ENU, or cartesian).
  - For the 360 walk, COLMAP ships `python/examples/panorama_sfm.py`, which uses `pycolmap.panorama` with a default `PERSPECTIVE_OVERLAPPING` render type.
- **New this month and relevant: FlexGlue in COLMAP main.** Lindenberger P., Sarlin P.-E., Miksik O., Pollefeys M., "FlexGlue: Sparse-to-Dense Feature Matching and Visual Disambiguation", arXiv 2610.32976 (2026-10-23), https://doi.org/10.48550/arXiv.2610.32976; code https://github.com/cvg/FlexGlue (MIT).
  - It predicts whether a pair is covisible at all, rejecting look-alike pairs such as repeated facades. For relocalization, that means fewer false poses.
  - COLMAP merged "Add FlexGlue feature matcher" (#4908, 2026-11-01 13:33 MST) and mirrored the ONNX models in the release `models-flexglue-v0.1` (2026-11-21 12:54 MST; PR #5061 merged 2026-11-22 08:18 MST).
  - Per PR #5061, the descriptor contains a **DINOv3 ConvNeXt-B backbone under the DINOv3 License**.
  - It is on `main` only; the latest numbered release is still 4.2.1 (2026-09-29).
- **Tie to LidarBC:** use the existing Kaslo georef work (`2026-11-03-gopro-max-gpmf-colmap-georef.md`, `2026-11-18-kaslo-georef-research.md`). Georeference the 360-walk model once to the LidarBC-tied frame. Every relocalized photo then inherits that frame, and its pose can be checked against the 1 m DEM: the camera height above ground should be plausible for a handheld phone.

- **Why it matters:** geolocating ad-hoc phone progress photos to the build-site model turns them into dated, positioned observations for the splat and epoch timeline in Cesium, without a drone flight.
- **Implementation note:** First run a like-for-like test on the same data:
  1. Build a COLMAP model from one GoPro Max walk (export the equirect frames; `panorama_sfm.py`).
  2. Georeference it with `model_aligner`.
  3. Localize about 30 phone photos with hloc (MegaLoc or NetVLAD retrieval + SuperPoint/LightGlue) and also with COLMAP `image_registrator`.
  4. Log inliers per photo, and hold out 3–5 photos taken at surveyed spots to measure the actual error.

  Only then decide whether MultiSet's free tier is worth a side-by-side on the same walk. Don't quote its sub-5 cm figure until it is measured.

## 3. visloc-rs: SfM, MVS, VI-SLAM, 3DGS and map-based localization in Rust (lead)
- **Sasaki R. (@rsasaki0109) and contributors (2026).** https://github.com/rsasaki0109/visloc-rs. Luke's lead was the X post of 2026-11-22 13:47 MST (https://x.com/rsasaki0109/status/2124605792259301387: "reached 200 GitHub stars"). I read the README, Cargo.toml, LICENSE-MIT, `docs/gps_prior_sfm.md` and the v0.4.0 release notes.
- **Maturity:**
  - Repo created 2026-05-05. Releases: v0.1.0 (2026-05-07), v0.2.0 (2026-09-14), v0.3.0 (2026-10-24), **v0.4.0 (2026-11-16 20:47 MST)**.
  - Very active: at least 12 commits on `main` between 2026-11-21 20:15 and 2026-11-23 03:13 MST, including PRs #537, #545, #546 and #548–#551; last push 2026-11-23 06:38 MST. 236 stars and 21 forks at check time.
  - Rust ≥1.88; GPU work runs through wgpu, with optional CUDA backends.
  - **Not on crates.io** (the API returns "crate does not exist"). The v0.4.0 notes say crates.io/PyPI publishing "was not done for 0.4.0"; it ships as a GitHub release with Linux/Windows/macOS binaries.
- **Licence:** `Cargo.toml` declares `MIT OR Apache-2.0`, and the repo has both LICENSE files. GitHub's API shows "Other" only because of the dual files. One README GIF credits OverMaps360 data under CC BY-NC 4.0, which affects that data only, not the code.
- **Reads COLMAP models: yes.** "Models are read and written in COLMAP format". The Python bindings (`bindings/python`, pyo3 + maturin, build-from-source) do COLMAP text/binary I/O and PnP + RANSAC localization.
- **Relocalizes photos against a map: yes.**
  - The README demo localizes a query photo against COLMAP's South Building model (`deep_localization_demo`). `localize_with_unknown_focal` (P4Pf) handles photos with no EXIF: 36 of 38 ETH3D courtyard photos localized at 1.0 % centre error.
  - The ROS 2 node `visloc_localize_node` localizes images against a COLMAP model.
  - Reported benchmarks: OpenLORIS, 98.96 % of 1,250 held-out frames localized, median 2.9 mm. EuRoC MH_02 against an MH_01 map, 81.2 % at 1.8 cm RMSE. These are robot and indoor datasets; there is **no outdoor phone-vs-360-walk benchmark**.
- **Other relevant features:**
  - `gsplat_photos` goes from photos to a 3DGS splat and mesh with "no COLMAP or Python". The README reports South Building, 128 JPGs: held-out PSNR 22.77 in 37 min. It also says the 3DGS step is faster than brush 0.3 on 5/5 benchmark scenes.
  - `--equirect` takes 360 panoramas. `--insv` is Insta360-only; GoPro `.360` is not mentioned.
  - Experimental GPS-prior SfM (COLMAP `pose_prior_mapper`-style robust Sim(3) + priors). On a 158-image drone block with real onboard GNSS: model shape right to 2.5 cm (0.47 m without priors); camera error 0.18 m with the GNSS bias removed, vs 1.72 m for the raw GNSS.
  - Semantic splats from SAM 3 labels.
  - README: "LiDAR is not supported."
- **Why it matters:** this is a single-binary, permissively licensed, COLMAP-compatible alternative for item 2's relocalization step, and potentially for the whole photo → splat path on CPU or any GPU (the box has no CUDA). It is a candidate open replacement for MultiSet for the Kaslo photo-relocalization lead.
- **Implementation note:** Treat it as **evaluate, don't depend** for now: pre-1.0, very fast-moving, with a breaking API change in 0.4.0 (`GpuMatcher::match_pairs` now returns a `Result`). Test it on the box against the same georeferenced COLMAP walk model used for hloc in item 2, using the same phone photos and held-out check points. Pin a release tag (v0.4.0), not `main`. No LiDAR input means LidarBC tie-in stays on our side, via `model_aligner` or our existing georef.

## 4. TAF-CSF: terrain-driven, parameter-adaptive cloth-simulation ground filtering for mountainous ALS ★ Top 3
- **Gao F., Ning Y., Sun W., Shi H., Wang W., Liu T., Kong T. (2026).** "TAF-CSF: a Terrain-Driven Parameter-Adaptive Method for Airborne LiDAR Ground Filtering in Complex Mountainous Areas." *PFG – Journal of Photogrammetry, Remote Sensing and Geoinformation Science*, published 23 Nov 2026 (received 21 May 2026, accepted 22 Oct 2026). **Read: full text (UBC OpenAthens / Springer, 18 pp., 2026-11-23).**
- **Summary:** TAF-CSF leaves the cloth-simulation mechanism of CSF unchanged and instead assigns spatially varying parameters (cloth resolution, iterations, rigidity class, class threshold, plus a post-process slope threshold) from local terrain descriptors: units are partitioned, candidates are ranked with a geometry-constrained, label-independent score in a coarse-to-fine search, and Random Forest / XGBoost extend the class-level settings across the cloud. On the authors' 9.0 km² Tianmeng Mountain set (97.9 M points, 10.9 pts/m²) it reached OA 92.4%, recall 91.1%, precision 92.2% and F1 91.6% on 100 representative units used in development (Table 3), and OA 90.5% (F1 89.6%) on the steep-slope subregion (Table 5); a stricter 45-unit held-out test with 500 m spatial-group separation gave F1 0.8600 versus 0.8463 for global CSF (Table 4). External validation on OpenTopography's Illilouette Creek Basin set (https://doi.org/10.5069/G96M351N) gave OA 90.0%, recall 92.0%, precision 84.0% and F1 87.8% (Table 8) — recall-favoring, with precision 5.0–5.3 points below PTD and SMRF.
- **Why it matters:** Kaslo-area LidarBC tiles are steep, forested Kootenay terrain, exactly where one global ground-filter setting fails. This gives a recipe for re-filtering ground where delivered class-2 points look wrong, or for our own drone photogrammetric clouds, with no training labels needed.
- **Link / DOI:** https://doi.org/10.1007/s41064-026-00430-w
- **Implementation note:** The full text has no code-availability statement and no repository. Tianmeng data are not public (data-ownership restriction); Illilouette is. PDAL already has `filters.csf`. Prototype per-tile CSF parameters chosen by slope/relief/roughness, scored without labels as the paper does, and compare against delivered class 2 on a Kaslo tile. Treat the 92.4% OA as a representative-unit figure, not a held-out score. The authors also warn that these point-classification metrics are not direct evidence of improved DTM elevation accuracy.

## 5. Power Line Detection in Point Clouds with Point-SAM and RANSAC (PowLiDFR dataset)
- **Dalitz C., Waedt O., Goebbels S., Shamsadini Motlagh M., Gerzabek G. (2026).** arXiv 2611.21438 (v1 2026-11-16 10:25 MST, announced Nov 17), accepted for VISAPP 2027. Open access; abstract plus arXiv HTML read.
- **Summary:** The paper segments power-line points from ground and vegetation in airborne laser scanning, comparing rule-based discrimination with transfer-learned Point-SAM. It then fits individual lines with a derived 3-point **RANSAC for 3D catenaries**, compared against TriplClust. On the new public PowLiDFR dataset, cut from IGN's French LiDAR HD between pylon pairs at less than 9 to over 45 pts/m², unsupervised transfer learning beat the rule-based segmentation, and RANSAC followed the catenary shape better than the non-parametric method.
- **Why it matters:** wires are the main low-altitude hazard that a bare-earth DEM hides. A catenary model fitted from LidarBC point clouds (not the DEM) gives line geometry for AGL-clearance checks in a flight planner.
- **Link / DOI:** https://doi.org/10.48550/arXiv.2611.21438 · dataset https://github.com/cdalitz/powlidfr (created 2026-11-20; **GitHub detects no licence file**, so check before redistributing)
- **Implementation note:** First check whether the relevant LidarBC LAZ tiles carry an ASPRS wire class. If so, start from those points; if not, use a height-above-DEM band plus linearity filter (PDAL `filters.hag_dem` with eigen features). Then fit per-span catenaries with the paper's 3-point RANSAC and buffer them as no-fly volumes in flypath and Cesium. Validate on PowLiDFR first. Its density range overlaps typical provincial ALS, but confirm Kaslo tile density.

## 6. AGE-Capture: Autonomous, General, and Efficient UAV Capture for High-Fidelity Scene Reconstruction (3DGS)
- **Jin X., Bu N., Frosi M., Guo Y., Ren W., Matteucci M. (2026).** arXiv 2611.26048 (2026-11-19 05:55 MST). Open access; abstract plus arXiv HTML read. **No code link found** in the paper HTML.
- **Summary:** This is an active-capture framework that scores candidate views by "renderability". It treats reconstruction-frontier viewpoints as the stopping criterion and decouples geometric exploration (depth/LiDAR) from RGB observation, which supports pinhole, fisheye and panoramic cameras through one ray interface. Across ten simulated scenes it reports mean PSNR **3.30–3.53 dB higher** than online baselines while using **58.2 %** of the common mission-time budget, with **91.0–93.3 %** lower peak GPU memory. Nine real-world flights ran on a quadrotor with a Jetson Orin NX 16 GB, Livox MID-360 and a 1920×1200 RGB camera at 10 Hz with 2 ms fixed exposure.
- **Why it matters:** it is the first recent paper to tie "when is the splat capture done?" to a computable coverage and renderability criterion. That is the question behind Kaslo re-flights and per-pad capture planning.
- **Link / DOI:** https://doi.org/10.48550/arXiv.2611.26048
- **Implementation note:** We can't run onboard closed-loop planning on a Mini 5 Pro. Borrow the *offline* idea instead: after each epoch, project a per-cell "renderability or reconstruction-frontier" score from the trained gsplat model plus COLMAP visibility onto the LidarBC DEM grid. Then auto-generate supplemental oblique waypoints only for low-scoring cells in the next flight plan.

## 7. AELF: Active Terrain-Aware UAV Exploration Using a Lightweight Framework
- **Li M., Cao X., Luo Y., Tao Y., Huang H., Xu B., Lu P. (2026).** arXiv 2611.27263 (2026-11-20 01:03 MST). Open access; abstract plus arXiv HTML read. **No code link found.**
- **Summary:** The method replaces 3D voxel exploration maps with a 2.5D map (height map plus 2D grid, built on UFOMap). That removes "blind voxels" (unobservable sky or overhead space), plans in 2D, then lifts paths to 3D with a terrain-traversability cost to avoid frequent altitude changes. Real-world tests explored more than 2,000 m² of cluttered forest and sloped terrain with up to 10 m of elevation change at up to 5 m/s, using a Livox MID360, Fast-LIO2 and an Intel NUC i7-1260P fully onboard.
- **Why it matters:** "plan in 2D on a height field, lift to 3D with a terrain cost" is exactly the cheap architecture a LidarBC-DEM planner can use. Their 2.5D map is our 1 m DEM, delivered ahead of time rather than built online.
- **Link / DOI:** https://doi.org/10.48550/arXiv.2611.27263
- **Implementation note:** In flypath's route optimiser, run A* or coverage on the DEM grid, then lift to 3D with a cost term that penalises altitude changes along the path, smoothing climb and descent rather than strict AGL tracking. Expose the penalty weight next to the AGL tolerance from item 1.

## 8. PennyGS: Full Resolution 3DGS Training in Minutes on Consumer GPUs (3DGS efficiency)
- **Nge N. J. S., Shi Y., Morin G., Gasparini S., Bhojan A., Ooi W. T. (2026).** arXiv 2611.27525 (2026-11-20 05:18 MST). Open access; abstract plus arXiv HTML read. Code: "We will release the code and scripts upon acceptance" (**not yet available**).
- **Summary:** Every stage of a 3DGS training step is optimised for full-resolution (4K) input on consumer GPUs: flat RGB colour with a directional cone opacity, fused projection and key emission, strided pixel sampling, an approximate tile SSIM, warp-per-splat backward and fused sparse Adam. At 30k steps it is the fastest of 10 methods on Mip-NeRF 360 and Tanks&Temples 4K on RTX 3060/3070/3090/4090, at least 3.9× faster than the next quickest, peaking below 2 GB of GPU memory. On an RTX 3060 a full-res Mip-NeRF 360 scene trains in 6 m 25 s; the paper's Fig. 1 shows 4 m 24 s on an RTX 3070 vs 23–33 min for LiteGS, LichtFeld, FastGS and Faster-GS.
- **Why it matters:** it makes full-resolution Mini 5 Pro stills (no downsampling) cheap per epoch. That could cut GPU-droplet hours for multi-epoch Kaslo splats, or make a small consumer GPU sufficient.
- **Link / DOI:** https://doi.org/10.48550/arXiv.2611.27525
- **Implementation note:** It's a watch item until code lands. The trade-offs to test then are flat RGB (no SH, so view-dependent effects on wet roofs and the water are lost) and strided sampling. Benchmarks are object/indoor scale, so test on one Kaslo pad at full res against gsplat 1.5.3 before switching.

---

## Also noted (not ranked)
- **Guo X., Shi H., Qi H., Tan Q., Li Q., Tang L. (2026).** "Multi-Source Fusion for Low-Altitude Flight Safety: A Reusable 3D Representation of Environmental Risk Factors." *Information Fusion* 105007, journal pre-proof. Received 27 July 2026, revised 8 Nov 2026, accepted 17 Nov 2026; the cover "cite as" line prints *Information Fusion* (2025), which is a production artifact — all dated events on the paper are 2026. **Read: full text (UBC OpenAthens / ScienceDirect, 20 pp., 2026-11-23).**
  - **Summary:** The paper defines a reusable, flight-state-decoupled 3D environmental risk factor (graded hazard in free space, not a binary occupancy grid) and predicts it with AirRiskNet, which fuses image semantics (frozen SAM 3) and LiDAR-supported geometry in a voxel volume, then incrementally merges multi-flight observations. On the OccuFly and UAVScenes benchmarks, AirRiskNet reaches MAE 0.0178 and 0.0657 respectively (Table 2), and the same scene representation can be conditioned on speed and platform parameters to make operational risk maps without retraining.
  - **Why it matters for BC LiDAR flight-planning apps:** a LidarBC DEM, or a binary occupancy layer, does not encode graded, speed-dependent clearance the way this representation does. The idea is a complement to a wire-hazard or terrain-clearance layer (item 5): keep a reusable 3D hazard field, then apply vehicle-specific safety envelopes afterwards. It is not a drop-in for DEM-based planning — the method is onboard multi-source perception on urban/scene benchmarks, and the paper contrasts itself with offline GIS risk maps.
  - **Link / DOI:** https://doi.org/10.1016/j.inffus.2026.105007
  - **Implementation note:** The pre-proof mentions no code or data release. Do not try to reimplement AirRiskNet for flypath; the authors themselves flag that the foundation-model frontend is too heavy for onboard use. The useful takeaway is the state-decoupling pattern: build a reusable 3D hazard field from LidarBC (and later drone LiDAR), then inflate it by speed, braking distance and platform size when planning a Mini 5 Pro leg.
- **3D UAV Path Planning in High-Density Transmission Corridors with Terrain and Electromagnetic Constraints.** Li J., Cui Y., Wang H., Ren N., Hou J., Puchi B., *Applied Sciences* 16(23):11568 (2026-11-22, CC BY 4.0), https://doi.org/10.3390/app162311568. This combines an OR-Tools router with a risk-aware 3D A* over a DEM plus a synthesised EMF field for a 500 kV corridor. The environment is synthetic. It is a pattern for adding a wire-proximity cost layer once item 5 gives line geometry.
- **COAST: Safe Flight Corridor Planner for Fast and Robust Snap Minimized Trajectories.** Pelaez A., Beard R. W., arXiv 2611.22447 (submitted to ACC 2027), https://doi.org/10.48550/arXiv.2611.22447. An A* front-end builds rectangular-prism corridors and a QP B-spline back-end gives a formal containment guarantee, with mean compute under 5 ms. Code: https://github.com/byu-magicc/Minimum-Snap-Trajectories. Useful for smoothing DEM-A* waypoints into flyable curves.
- **Risk Density RRT\*: Planning in the Space of Probability.** Paiola L., Grioli G., Bicchi A., arXiv 2611.22654 (accepted to IJRR), https://doi.org/10.48550/arXiv.2611.22654. It plans directly on path collision probability (optionally severity-weighted) rather than on cost under chance constraints. Relevant if DEM vertical error is ever modelled as an uncertain obstacle.
- **GOOSELoc: A Multimodal Benchmark for Ground-to-Aerial Localization in Unstructured Off-Road Terrain.** Deuser F. et al., arXiv 2611.16162, https://doi.org/10.48550/arXiv.2611.16162, data at https://gooseloc.github.io. It has 9,356 scenes over four seasons pairing orthophotos with surround RGB and LiDAR, and fine-tuned cross-view baselines "degrade substantially" off-road. It is a caution and benchmark for localizing ground photos against our ortho rather than a 360 walk (item 2).
- **SemLite-GS.** Wang T. et al., arXiv 2611.19773, https://doi.org/10.48550/arXiv.2611.19773, code https://github.com/IRIS-LAB-whu/SemLite-GS. Semantic-selective parallel PGSR training on large UAV oblique sets to produce lightweight building meshes. A possible route to a "just the house" mesh from the Kaslo splat.
- **Agreement Is Not Accuracy: LiDAR Elevation Errors Hidden in LiDAR-Camera Extrinsics.** Lee Y. K. et al., arXiv 2611.23972, https://doi.org/10.48550/arXiv.2611.23972. Systematic LiDAR elevation-angle biases get absorbed into extrinsics. The corrections reduced mean translation-reference distance from 7.57 to 3.04 mm across six rigs. Only relevant if a LiDAR + camera payload is ever fused.
- **Elevation-Consistent 3D Gaussian Splatting for Few-View Satellite Photogrammetry (ECGS).** Zhang B. et al., *Remote Sensing* 18(22):3967, https://doi.org/10.3390/rs18223967 (CC BY 4.0). Tested on DFC2019/IARPA 2016. Watch only, for satellite (SkySat) context layers.
- **LiDAR-assisted 3DGS for surface deterioration mapping.** Yu Y. et al., *npj Heritage Science* (2026-11-18, CC BY-NC-ND), https://doi.org/10.1038/s40494-026-03090-6. It projects SAM 2-assisted 2D masks into a point cloud and a 3DGS model. It is a pattern for the 2D-mask-to-splat step in the imagery-AI plan.
- **DOOM-GS** (arXiv 2611.22805, out-of-core training for massive *dynamic* GS) and **Cross3DGS** (arXiv 2611.22240, Vulkan cross-vendor 3DGS trainer, WACV 2027 workshop): watch only.

## Imagery-AI lead (from `2026-11-22-imagery-ai-pipeline-research.md`): folded in, not repeated
That file already ranks and verifies these picks, so this week only adds what changed or is new. Each ID was re-checked on the arXiv API today.
- **No change; keep as ranked there:**
  - SAM 3 / SAM 3.1 (exemplar-first prompting, supported by Dabaja & Celik, arXiv 2607.09583).
  - DINOv3 + dino.txt.
  - SpotDiff (arXiv 2611.17172; still no code found).
  - VHR-Bench (arXiv 2611.08003).
  - RF-DETR-Seg (latest release 1.12.1, 2026-11-12 06:24 MST, so nothing new in window).
  - D-FINE-seg.
  - OmniOVCD.
- **Cross-links found this week:**
  - visloc-rs (item 3) assigns SAM 3 labels to Gaussians: "semantic splats", 89.8 % held-out pixel agreement on MeetingRoom_In per its README. This is a licence-clean (MIT/Apache code) Stage-4 option that the 11-22 file didn't have.
  - LichtFeld-Studio 0.5.4.3 (tools table) adds SAM2.1 video masking and LLMDet text masks, which could remove the GoPro operator from 360 frames before SfM.
- **New watch-list entries (arXiv, this window):**
  - **LIND**, training-free building change detection with example-induced discriminants, using one frozen ViT, no text prompts and no auxiliary segmenter (Lu, Hong, Peng, arXiv 2611.22964, https://doi.org/10.48550/arXiv.2611.22964). An alternative to SpotDiff's stack for the epoch-change step.
  - **Puzzle**, open-vocabulary RS segmentation (arXiv 2611.19146).
  - **InterRSGaussian**, interactive multi-view instance segmentation in 3D RS scenes (arXiv 2611.20425).

  Abstract or title only; licences not checked.

---

## New tools/libraries worth tracking (verified versions and dates, MST)

| Tool | Version / change | Date (MST) | What's relevant | Source |
|---|---|---|---|---|
| **COLMAP (main)** | FlexGlue matcher (#4908, merged 11-01); model mirror `models-flexglue-v0.1`; `models-loma-v1.0.0`; ONNX Runtime 1.32.0 mirror (#5053) | 11-21 12:54 / 11-21 12:58 / 11-18 03:33 | Covisibility-aware matching for relocalization (item 2); the FlexGlue descriptor is under the DINOv3 License. Also merged 11-22: undistorter "target camera" option (#4996), `refine_intrinsics` in automatic_reconstructor (#4986) | https://github.com/colmap/colmap/releases/tag/models-flexglue-v0.1 |
| **LichtFeld-Studio** | v0.5.4.3 | 11-23 03:48 | 360 panoramas train as six pinhole views and fisheyes as five with `--undistort`; optional pose refinement (`--pose-opt`); calibration correction on by default (per-image warp for rolling shutter/stabilisation); steps 17 % faster (median of 7 scenes); SAM2.1 video masks. **GPL-3.0** | https://github.com/MrNeRF/LichtFeld-Studio/releases/tag/v0.5.4.3 |
| **visloc-rs** | v0.4.0 | 11-16 20:47 | See item 3 | https://github.com/rsasaki0109/visloc-rs/releases/tag/v0.4.0 |
| **PX4** | v1.18.0-rc2 | 11-17 11:54 | Flight-test pre-release; distance-aware "bingo fuel" return back in `COM_LOW_BAT_ACT`; safety-switch enum flipped vs rc1; estimator fixes. The rc2 notes don't mention the SIH GeoTIFF-terrain PR (#29619) highlighted last week, so it is not confirmed in the release branch | https://github.com/PX4/PX4-Autopilot/releases/tag/v1.18.0-rc2 |
| **ArduPilot Copter** | 4.7.3 stable | 11-19 15:28 | Vibration-failsafe fix (upgrade recommended for 4.7.0–4.7.2); `ATC_INPUT_TC` scaling note. No terrain-following changes listed | https://discuss.ardupilot.org/t/copter-4-7-3-released/146256 |
| **MAVSDK** | v4.2.1 | 11-17 16:01 | Bug fix: action no longer arms after a failed switch to Hold (#3221) | https://github.com/mavlink/MAVSDK/releases/tag/v4.2.1 |
| **hotosm/drone-tm** | 2026.13.1 | 11-16 09:23 | Flight-planner button now available without locking the task | https://github.com/hotosm/drone-tm/releases/tag/2026.13.1 |
| **splat-transform** | v3.12.0 | 11-19 06:43 | SOG SH palette sized from a colour-error target (#383) | https://github.com/playcanvas/splat-transform/releases/tag/v3.12.0 |
| **SuperSplat** | v3.9.0 / 3.9.1 / 3.9.2 | 11-17 10:35 / 11-19 06:37 / 11-19 09:01 | GSAF timeline sequences (multi-epoch playback); publish with LODs from 1M splats; export-dialog fix | https://github.com/playcanvas/supersplat/releases |
| **PDAL (main + 2.10 backport)** | #5180 / #5187 vendored arbiter update | merged 11-22 08:09 / 11-22 18:38 | Fixes IMDS/ECS credentials, caBundle and curl retries for remote (S3-style) reads. Last week's `filters.georeference` fix is still unreleased (latest 2.10.2) | https://github.com/PDAL/PDAL/pull/5180 |
| **CesiumJS (main)** | #14055 "Expose MVT source layers as feature layers"; #13867 MVT tiles on demand | merged 11-19 12:55 / 11-16 19:29 | Follow-up to last week's `MVTDataProvider` action item; 1.148 is not released yet (latest 1.147, 2026-11-02) | https://github.com/CesiumGS/cesium/pull/14055 |

**No new release in window (checked 2026-11-23):**
- PDAL 2.10.2, python-pdal 3.5.5, laspy 2.7.0, lazrs 0.9.0 (already noted 11-16), Open3D 0.20.0 (no merged PRs in window), OMPL 2.0.2 (none)
- lidR 4.3.3 (CRAN), WhiteboxTools v2.4.0, whitebox (PyPI) 2.3.6, whitebox-workflows 2.0.6
- gsplat 1.5.3 (no merged PRs in window), nerfstudio 1.1.5, pycolmap 4.2.1, GLOMAP 1.2.0, Brush 0.3.0, Spark 2.4.0
- ODM 3.6.2, WebODM 4.0.1, PotreeConverter 2.1.5, GDAL 3.13.3, py4dgeo 1.2.1, CloudCompare v2.14.beta3, 3DTilesRendererJS v0.5.4, hloc v1.4

**LidarBC:** I did not re-search LidarBC/GeoBC news this week (not done; see the 11-16 note for the last coverage figure).

**Action items for Luke's own code:**
1. Make AGL (DEM-relative) the default altitude mode in flypath, with per-leg AMSL comparison (item 1). The full text now confirms the density and vertical-RMSE gains, but it still does not state planned heights, so keep DEM-sampled AGL rather than a fixed offset.
2. Run the relocalization bake-off on one GoPro Max walk: hloc vs COLMAP `image_registrator` vs visloc-rs, with held-out check photos. Try MultiSet's free tier only afterwards (items 2 and 3).
3. Prototype a wire-hazard layer: LidarBC points → catenary RANSAC → Cesium no-fly volumes (item 5).
4. Try LichtFeld 0.5.4.3 `--undistort` plus pose refinement on one 360 walk (GPL-3.0; local tool only).

---

## Unverified / gaps
- MultiSet accuracy ("sub-5 cm median") and latency are vendor claims. The "34/34" figure is from the X post text only, and the video shows confidence labels (0.928, 0.902) but no error metric.
- Lim (item 1) still does not state planned AGL/AMSL altitudes or the source DEM used for terrain following; vertical accuracy rests on three CPs. The RTK-vs-GNSS comparison also lacks a record of satellite count, geometry and RTK fix ratio.
- Gao (item 4) and Guo (Also noted) full texts mention no public code. Tianmeng data are not public; Illilouette is.
- PowLiDFR repo licence: GitHub detected none.
- Code is not yet public for AGE-Capture, AELF or PennyGS.
- Five Crossref topic queries failed twice with HTTP 429 ("UAV path planning terrain", "terrain following UAV", "Gaussian splatting UAV", "oblique UAV image 3D reconstruction", "genetic algorithm UAV path planning mountainous"). arXiv coverage for those topics came from the listings, but journal coverage for them is incomplete this week. IEEE Xplore and ScienceDirect were not searched directly.

## Leads file
`leads-for-next-digest.md`: the three 2026-11-22 leads (visloc-rs, MultiSet, imagery-AI picks) were moved to "## Used", each marked "used 2026-11-23". "## Open" is now "(none)".
