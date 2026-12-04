# LiDAR + Aviation Research Digest: 31 Oct 2026 (baseline, full-text revision 1 Nov 2026)

## Changelog
- **1 Nov 2026, ~3:05 PM (UTC-6) (rev 2).** I read the UBC library-bot PDFs (pdftotext) for items 1, 2, 3, 5, 7 and 10 and the four Elsevier also-noted papers. Those items now carry **Full text read** tags and give concrete algorithm steps, cost terms, parameters and datasets. Corrections from the full text:
  - **Item 1:** the 100% feasibility was shared by all iterative baselines; the real gap is naïve RRT* smoothing (76%/84%). It runs on a 30 m DEM with 20 m clearance, 30° pitch and a 50 m turn radius.
  - **Item 2:** it was tested on *synthetic* sinusoid/Gaussian-peak terrain, not a real DEM. Its "safety margin" is an obstacle-distance sigmoid plus a post-hoc altitude lift.
  - **Item 3:** the RMSEs are *internal* differences against a same-acquisition reference, not absolute accuracy.
  - **Item 5:** the <60 m figure is *above canopy*, all flights used non-repetitive mode, and the open data paper is linked.
  - **Item 7:** the results are on *simulated* L-system trees and need a normalised-3DGS training variant.
  - **Item 10:** the LiDAR depth gain was vs its own ablation; plain 3DGS had slightly *better* depth, and tests used only 16–48 low-resolution views.
  - **New:** a code link for GS-Calib (autcon, repo confirmed via GitHub API) and a "LiDAR init alone can hurt rendering" finding (JVCIR) were added to the checklist.
  - **Still to do:** the SPIE RGFNet full text failed with a 503 and needs a retry. Items 4, 6, 8 and 9 are unchanged: 6, 8 and 9 were already read from arXiv HTML, and 4 is still abstract-only.
- **31 Oct 2026 (rev 1).** Baseline digest from abstracts, arXiv HTML and API metadata.

For Lucas Crawford: BC LiDAR flight-planning apps, Kaslo drone/GoPro + 1 m BC LiDAR → Gaussian splats, COG/STAC stack.
Window: mainly 15 Aug to 31 Oct 2026, plus a few older sources used only for the capture checklist.
Compiled 31 Oct 2026, about 1:57 PM PT.

**How this was checked.** Candidates came from the OpenAlex and arXiv APIs. Every DOI below was matched to its title through Crossref (journals) or DataCite (arXiv, Zenodo), and every doi.org link redirected (HTTP 302) on 31 Oct 2026. Summaries come from the abstracts and arXiv HTML; items tagged **Full text read** were revised on 1 Nov from UBC library PDFs. Tool versions come from the GitHub Releases, PyPI and CRAN APIs. No paywall or bot challenge was bypassed: MDPI and Springer full-text pages returned an Akamai challenge or HTML to curl, so those items were first summarised from their abstracts only; the UBC library bot later supplied the PDFs. Citation counts are all 0 or near 0 because everything is weeks old. Items are ranked by practical value for production flight planning on open BC LiDAR.

Files: `papers.csv` (27 rows; tiers: core / also-noted / library-pull / checklist-source). Raw API pulls are in `work/`.

---

## A. Terrain-aware planning and obstacle clearance

### 1. A Hybrid RRT*-DLPSO Method for Low-Altitude UAV Reference-Path Planning in Complex Mountainous Environments ★ Top 3
- **Liu H., Wang Z., Tian Y., Cao J., Sun Y., Minjie H. (2026).** *Drones* 10(9):701, published 15 Sep 2026. Open access (CC-BY). · **Full text read** (UBC library PDF, 1 Nov 2026).
- **Summary:** This is offline reference-path planning on a static DEM, resampled to 30 m in UTM and queried with bilinear interpolation. A path is 9 interior control points (27 variables) fitted with chord-length cubic splines and sampled every ≤7.5 m (¼ of the DEM cell). Hard constraints are 20 m terrain clearance, z ≤ 5000 m, |pitch| ≤ 30° and a 50 m minimum turn radius, aggregated as a normalised violation V and ranked feasibility-first (feasible paths always win, then lower J). The soft cost is J = 0.25·length + 0.50·mean altitude + 0.167·pitch² + 0.083·curvature², with weights from the Best–Worst Method. RRT* (10 seeds, 200 shortcut passes, step and rewire radius 0.02 and 0.04 × domain diagonal) is compressed to the 9 sharpest-turn nodes and refined by PSO (200 particles × 500 iterations, w 0.9→0.4) plus DE (F 0.5, CR 0.9) and Mantegna Lévy kicks (β 1.5) on stagnation. Final splines are certified by a 0.5 m prescreen plus interval-arithmetic bisection against cell min/max DEM elevations. RRT*-DLPSO was 100% certified feasible on 3 DEMs from Tianditu (SW China, 50 runs each) with a 3.9–6.4% lower mean J than the best competitor. Runs took about 1–2 min in single-threaded Python.
- **Why it matters:** This is the most directly portable terrain planner this pull: a raster DEM, explicit clearance, pitch and turn-radius limits, and a conservative certification step for the final spline. **Correction vs the abstract-only version:** 100% feasibility is not unique to this method; every iterative baseline also hit 100%. The real finding is that naïvely smoothing an RRT* path broke feasibility in 24% (Scenario 1) and 16% (Scenario 3) of runs. The authors also call the 20 m clearance a deterministic buffer, not a guarantee, because DEM, resampling and tracking error are not modelled.
- **Link:** https://doi.org/10.3390/drones10090701
- **Implementation note:** (1) Port the interval certifier first. For each spline interval, take the max DEM vertex over every cell its horizontal bounding box touches as a conservative terrain bound, and bisect until the interval passes, fails, or hits depth 24 / 200k evaluations. It slots directly onto a BC 1 m DEM COG read with rasterio windows, and pairs naturally with the per-cell confidence buffer from item 3 (replace their constant H_safe = 20 m with H_safe + k·σ_cell). (2) Use their lexicographic (feasible, V, J) comparator in our A* or optimiser. (3) The weights favour low absolute altitude (w_H = 0.5); for camera capture we would instead weight AGL consistency (constant GSD). (4) Their parameters were tuned for 30 m DEMs, and the authors say to re-run the sensitivity sweep at other resolutions. No code: DEMs and configs are only available on request.

### 2. A Two-Layer Framework Integrating Bidirectional A* and Genetic Algorithm for Low-Altitude UAV 3D Path Planning
- **Jiang W., Yan Y., Zheng J., Deng P., Dong J. (2026).** *Algorithms* 19(11):945, published 30 Oct 2026. Open access. · **Full text read** (UBC library PDF, 1 Nov 2026).
- **Summary:** Stage 1 is a bidirectional A* on a grid. Its heuristic is inflated, F = G + e^α·H, during the first 30% of expansions, then α decays to 0 to restore admissibility. Its cost is G = Σ(ΔL + C_threat + |Δh|), where C_threat = Σ w_k / (1 + e^(−β(d_k − d_safe))) is a sigmoid on distance to obstacles, and nodes closer than d_safe are hard-excluded. Next comes B-spline smoothing that pushes points out along the obstacle distance-field gradient. Stage 2 is a GA with 100 individuals × 200 generations seeded with the A* path, tournament k = 3, 10% elitism, and Gaussian, altitude and B-spline 'path-shaping' mutations with adaptive p_c/p_m. Its fitness is 1/(α₁L + α₂T + α₃H + α₄S). A final pass B-spline smooths again, raises any point below terrain + h_safety (bicubic terrain lookup), and locally re-optimises segments with pitch > 30° or excessive curvature. Runtime was 0.325 s (74% in the GA), versus tens of seconds for RRT*.
- **Why it matters:** It is a cheap, deterministic-ish A* upgrade path, but treat its numbers cautiously. **Correction vs the abstract-only version:** the tests use *synthetic* terrain (sum-of-sinusoids plus Gaussian peaks on a ~46×46-cell grid, 154–244 m relief) with 0/100/300 random cylinders (5–40 m tall). They do not use a real DEM. The authors only claim real DEM input is a drop-in swap. The 'safety margin' is an obstacle-distance sigmoid plus a forced altitude lift after smoothing, not an AGL-clearance term inside A*. The 30° pitch limit and 6/5 m/s climb/descent rates are M300 RTK figures.
- **Link:** https://doi.org/10.3390/a19110945
- **Implementation note:** The bidirectional search and the decaying heuristic inflation (weighted A* early, exact A* late) are the low-risk wins for our A* layer. For terrain, our version of their C_threat should be a sigmoid on *AGL deficit* from the BC DEM or DSM, w/(1 + e^(−β(req_AGL − (z − DEM))))), rather than on distance to cylinders. The 'lift points below terrain + h_safety, then re-check pitch' post-pass is easy to add, but it can create pitch violations, which is why they re-optimise locally. Set γ_max from Mini 5 Pro climb and descent performance, not the paper's M300 values. No code: 'contributions included in the article'.

### Also noted (planning/clearance)
- **Terrain-Aware Local Path Planning with Global DEM Data Integration for Autonomous UGV Navigation.** Singh D. et al., arXiv 2608.17038 (17 Aug 2026), https://doi.org/10.48550/arXiv.2608.17038. A global A* runs on a low-resolution DEM and onboard LiDAR corrects it locally (Gazebo: 95% obstacle avoidance, mean slope 8° → 2.7°). The work is on a ground vehicle, but the "coarse DEM global + live LiDAR local" split is the pattern for flying the BC DEM with the Mini 5 Pro's forward LiDAR as the local safety layer.
- **Multilayer Evaluation of Vertiport Departure Directions Under Urban Obstacles and Wind.** Jeong S., Li M. Z., Song K., arXiv 2610.21324 (15 Oct 2026), https://doi.org/10.48550/arXiv.2610.21324. It scores every departure azimuth by obstacle clearance at 3 climb-angle layers plus 10 years of wind. The same azimuth-sweep could rank launch and landing directions for Kaslo takeoff sites or BC heliports using a LiDAR DSM.
- **Autonomous Obstacle Avoidance and Navigation Technologies for UAVs Based on LiDAR: A Review.** Pavlova S. et al., *Applied Sciences* 16(19):9523 (2026), https://doi.org/10.3390/app16199523 (OA). A current map of LIO/SLAM, distance-field mapping and planners.
- **Parameter Sensitivity Analysis for Aerial LiDAR-Inertial Odometries in low-altitude flights.** Milijas R., Martínez-de Dios J. R., Bogdan S., arXiv 2609.12837 (11 Sep 2026), https://doi.org/10.48550/arXiv.2609.12837. Gives FAST-LIO2 and Cartographer tuning recommendations if you ever carry a real LiDAR payload.

## B. LiDAR/DEM quality, acquisition and pipelines

### 3. Ground-return density and internal vertical differences in 1 m airborne lidar terrain models ★ Top 3
- **Kesikoğlu M. H. (2026).** Journal on DergiPark (Turkish Journal of Applied Geomatics and Sciences), published 30 Sep 2026. Open access (PDF read in full). · **Full text read** (UBC library PDF, 1 Nov 2026).
- **Summary:** Four sites of 2.2–3.4 km² (after a 50 m edge exclusion) come from two USGS 3DEP acquisitions (S1–S3 in Utah, S4 in Idaho), using provider ground classes without reclassification. 10% of ground returns were withheld once, and the other 90% built a reference 1 m DTM (linear Delaunay TIN evaluated at cell centres). The ground set was then thinned 128-fold, from 4 to 0.03125 pts/m², with a random-origin lattice that keeps one point per occupied cell. Lattice width was bisected until realised density was within 0.5% of target; there were 5 repetitions, and 155 balanced plus 60 random surfaces in total. At 1 pt/m², RMSE was 0.010–0.084 m by site and, pooled by slope, 0.016 / 0.037 / 0.035 / 0.116 m for 0–5° / 5–15° / 15–30° / >30°. Error also rose with the non-ground first-return fraction (NFRF, a canopy proxy). Random thinning raised RMSE 13–21% at the flat site and 78–120% at the steep site. Total return density says little about ground density: S4 had 34.7 returns/m² but only 3.07 ground returns/m² (NFRF 0.885).
- **Why it matters:** BC tiles advertise total density, but clearance quality depends on *ground* density and slope. **Correction / caveat vs the earlier note:** these RMSEs are *internal differences* relative to a denser reference DTM from the same acquisition ("not absolute vertical accuracy"). They capture interpolation sensitivity only, not sensor, classification or datum error. So they are a lower bound on DEM uncertainty and should be added to, not substituted for, the BC tile's stated vertical accuracy. The >30° class was worst at every density, and 5–15° vs 15–30° were statistically indistinguishable.
- **Link:** https://doi.org/10.53030/tjags.2011590 · PDF https://dergipark.org.tr/en/download/article-file/6304256
- **Implementation note:** Per BC tile, compute a 1 m ground-count raster (PDAL `filters.range` Classification[2:2] → `writers.gdal` output_type=count, with the grid origin offset per the periodicity note in Also-noted), an NFRF raster (first returns that are not class 2 ÷ first returns), and Horn slope. The paper's 0.10 m internal tolerance was met at ground densities between ≤0.03 (S1, flat) and 1 pt/m² (S2, steep escarpment), so flag cells under about 1 ground pt/m² on slopes over 30° as low-confidence. Feed σ_cell into item 1's clearance certifier. Code is not public (available on request); the stack was laspy/lazrs, SciPy Delaunay and rasterio, so it is easy to reproduce.

### 4. How much data is enough? Sensor choice, scale, and point-density effects on terrain metrics in steep mountain forests
- **Grube G., Talbot B., Grigolato S. (2026).** *Scandinavian Journal of Forest Research*, published 19 Aug 2026. Open access per OpenAlex.
- **Summary:** The study compares ALS, UAV LiDAR, handheld LiDAR and UAV-SfM DTMs under dense canopy on steep slopes. Under canopy, UAV and handheld LiDAR beat ALS and SfM, and roughness was the strongest predictor of vertical error. At stand scale, 2–4 m grids with 5–10 ground pts/m² reached about 90% agreement with the reference.
- **Why it matters:** It confirms that photogrammetry/SfM from the Mini 5 Pro will not replace BC LiDAR for bare-earth under the forest canopy around Kaslo. Use the splats for appearance and keep LiDAR as the terrain truth. It also suggests coarser planning grids (2–4 m) are fine for route-level clearance.
- **Link:** https://doi.org/10.1080/02827581.2026.2715106
- **Implementation note:** Add a roughness/TRI layer (WhiteboxTools or `gdaldem TRI`) as a second confidence term beside ground density. Plan global routes on a 2 m resample, and check final clearance on the native 1 m DEM.

### 5. Impact of UAV flight parameters and acquisition context for canopy height and trunk diameter measurement using LiDAR
- **Battista C., Frappart F., Schwartz M., Baup F. (2026).** *Annals of Forest Science*, published 13 Oct 2026. Open access. · **Full text read** (UBC library PDF, 1 Nov 2026).
- **Summary:** The plot was a 0.23 ha poplar plantation in SW France. There were 22 DJI M300 + Zenmuse L1 flights in 2024–25, all in **non-repetitive** scan mode (77.2° vertical FOV, chosen for trunks), with parallel grids, 8–43 m line spacing and a 120 m altitude cap. Altitude, speed and density covaried, so this was not a factorial design. Canopy height was robust under nearly all settings: best RMSE 0.33 m vs TLS, with about 1000 pts/m² and altitude under 60 m *above canopy*. Speed (1.7–4 m/s) and line orientation did not matter for height. DBH was demanding: best RMSE 3.2 cm (Flight 9, 3838 pts/m², 80% vs 70% side overlap, about 127 pts per stem slice), and high-altitude, low-density flights reached 17–29 cm. Generous plot margins let Flight 10 work at 80 m and 1006 pts/m² (RMSE 4.4–6.9 cm). Flying along rather than across the rows changed DBH RMSE from 7.6–13.3 cm to 4.1–9.3 cm.
- **Why it matters:** These are evidence-based presets if the app ever plans payload-LiDAR missions (not the Mini). The key non-obvious one is that buffer margins beyond the AOI trade directly against altitude and speed. **Correction:** the <60 m figure is height above canopy, not AGL. DJI recommends *repetitive* mode for topographic and DTM work; the authors chose non-repetitive for stems.
- **Link:** https://doi.org/10.1186/s13595-026-01371-5
- **Implementation note:** Add a 'LiDAR payload' preset table: target density → altitude above canopy / speed / line spacing / side overlap (70% vs 80%) / returns (triple) / AOI margin, with an option to align lines with stand rows. Data are open: the UAV LiDAR data paper is Baup et al. 2026, Data in Brief, https://doi.org/10.1016/j.dib.2026.113234 (useful as a test dataset; DOI taken from the paper's Data Availability, not separately resolved).

### Also noted (pipelines)
- **Hidden periodicity in LiDAR point-count rasters.** Urias A., EarthArXiv preprint (26 Sep 2026), https://doi.org/10.31223/X5TV40. LAS 1 cm coordinate quantisation plus raster cell grids create striping in point-count rasters, tested in PDAL and lidR. Shifting a 10 cm grid by 5 mm cut the per-cell count error from 11.6% to 0.5%. **This directly affects the density COG in item 3**: use cells of 1 m or more, or offset the grid origin.
- **Integrating Machine Learning with Open-Source GIS for Reproducible High-Resolution Terrain Classification and Hazard Mapping from UAV LiDAR Data.** Kranjčić N. et al., ISPRS Archives L-4-W1-2026 (29 Aug 2026), https://doi.org/10.5194/isprs-archives-L-4-W1-2026-127-2026 (OA). A reproducible QGIS + PDAL + Python workflow (ground classification → geomorphometry → RF/SVM/GB) for slope-hazard layers.
- **Superpoint-driven Robust Interpolation Filtering (SPRIF) for DEM generation.** *Optics & Laser Technology* 204:116767 (2026), https://doi.org/10.1016/j.optlastec.2026.116767. **Paywalled; full text read.** The pipeline:
  - splits the cloud into superpoints and scattered points, with a robust plane fit per superpoint;
  - extracts ground seeds with longitudinal and transverse profiles;
  - fits a terrain-feature-aware robust thin-plate spline as the reference surface;
  - classifies ground at multiple scales with slope-adaptive thresholds.

  It had the lowest mean total error on OpenGF (3.42%, 27.1% below the best of 9 filters). On a private dataset of more than 70 pts/m² it scored 0.082 m RMSE against GNSS checkpoints. No code is released; the data statement cites OpenGF only. It is only worth having if BC provider ground classes look poor on steep slopes.
- **RGFNet: scene-adaptive airborne LiDAR ground filtering for robust DTM generation.** Li N., *J. Applied Remote Sensing* 20(4):044502 (14 Oct 2026), https://doi.org/10.1117/1.JRS.20.044502. **Paywalled; full text not yet retrieved (SPIE 503 on 1 Nov, retry).** Reports 96.06/92.51/95.27% mIoU on OpenGF, strongest in sparse mountainous terrain. Worth it if BC tile classification is poor in a test area.

## C. Capture planning for 3D reconstruction

### 6. Ground Sample Distance Constrained k-Coverage Viewpoint Planning via Set Multi-Cover Formulation
- **Bin Khalid W., Yeum C. M. (2026).** arXiv 2610.36450, 27 Oct 2026. Open access.
- **Summary:** Viewpoints must observe every surface voxel at least k times while meeting a GSD bound, with distance, view-angle, FOV and occlusion tests applied. Selection is cast as set multi-cover and solved with a deficit-weighted greedy algorithm that comes within 3–16% of the ILP optimum in viewpoint count. The authors argue that overlap heuristics do not guarantee multi-view coverage.
- **Why it matters:** It is the formal version of "consistent GSD + enough views" for splat capture. Our surfaces can come straight from BC LiDAR (DEM/DSM voxels), so the planner can guarantee coverage before anyone flies.
- **Link:** https://doi.org/10.48550/arXiv.2610.36450
- **Implementation note:** Voxelise the BC LiDAR DSM (PDAL `filters.voxelcenternearestneighbor`, or Open3D `VoxelGrid`) around the Kaslo target. Generate candidate views along surface normals at the GSD-derived distance, run the greedy multi-cover with k≈3–5, and then order the views into a flyable path with the A* layer above. No author code link was found in the arXiv HTML.

## D. Gaussian Splatting (3DGS)

### 7. AirSplan: Risk-Aware Motion Planning for Quadrotors in Cluttered 3D Gaussian Splats ★ Top 3
- **Isaacson S., Hong W., Skinner K. A., Vasudevan R. (2026).** arXiv 2609.21226 (to appear at IROS 2026), 18 Sep 2026. Open access. · **Full text read** (UBC library PDF, 1 Nov 2026).
- **Summary:** The planner runs receding-horizon (1 s horizons, 0.45 s compute budget each) and uses a **normalised** 3DGS (from Splanning), which has a closed-form upper bound on the probability that a sphere collides with the splat (erf products per Gaussian). The quadrotor's forward-reachable set is built from differential flatness with polynomial zonotopes and packed with 25 spheres. A GPU linear BVH over each Gaussian's 10σ bounding box limits each sphere query to nearby Gaussians (buffer 16,384) and cuts collision-check time from 122 to 42 ms. A cross-entropy sampler (96 samples × 20 iterations, collision weight 10⁴) optimises the trajectory parameters subject to collision risk ≤ β = 0.01, with a safe-brake fallback and bidirectional-RRT waypoints. On 100 procedurally generated L-system tree scenes × 5 start/goal pairs, it reached 81.2% success with 0% collisions, versus Splat-Nav 51.2% (48.8% stuck) and CATNIPS 28.8%. Ablations: 16–50% without the flat-output reachable set or the sampler.
- **Why it matters:** It is the clearest recipe for using a splat as a *probabilistic* obstacle map with a tunable risk level. **Caveat from the full text:** all scenes are *simulated* (PyRender images of synthetic trees, cameras on a sphere, depth-supervised training), and it needs the normalised-3DGS variant, not a standard gsplat/Inria splat. So it is not yet validated on real drone captures like Kaslo.
- **Link:** https://doi.org/10.48550/arXiv.2609.21226
- **Implementation note:** Near term, take the collision-probability bound idea without the full planner. Build a linear BVH over the 10σ bounding boxes of our splat's Gaussians and score candidate waypoints or segments (spheres sized to the Mini plus margin) for second-pass close-in capture, alongside the LiDAR DSM clearance raster. Our standard 3DGS would have to be retrained as a normalised splat for the bound to be valid. Using raw opacity as density is an approximation. The only code link in the paper is the lbvh dependency (https://github.com/ToruNiina/lbvh), with no author repo; tests ran on an RTX Pro 6000.

### 8. VDGS: Visibility-Driven Large-Scale 3D Gaussian Splatting for Aerial Scene Reconstruction
- **Yu H., Tang J., Wang Y., Gao Y., He S., Lai Z., Yang Y., Fu M. (2026).** arXiv 2609.23049, 19 Sep 2026. Open access.
- **Summary:** UAV capture gives uneven viewpoint coverage, which leaves some regions under-optimised in large-scale 3DGS. VDGS computes per-anchor visibility statistics and uses them to partition the scene and to compensate gradients in weakly observed regions, beating baselines under imbalanced view distributions.
- **Why it matters:** Kaslo shoreline, valley and town captures will be uneven (cliffs, water, trees). The same visibility statistic can also feed back into the planner as a "where to add views" signal.
- **Link:** https://doi.org/10.48550/arXiv.2609.23049
- **Implementation note:** After a COLMAP run, compute per-voxel view counts from the camera poses against the LiDAR DSM and flag cells below k (item 6). Fly a gap-fill mission over those cells before training.

### 9. When pose graphs are not enough: a failure analysis of pose-graph-based camera estimation for Gaussian splatting
- **Palanisamy S., Sabik A., Dolhasz A., Slavcheva M. (Matterport) (2026).** arXiv 2610.14090, 8 Oct 2026. Open access (HTML read).
- **Summary:** Exterior splat twins are flown to a fixed recipe: consumer-drone orbits at stepped altitudes with some vertical ascents, dense, sequential and GPS-tagged. A pose-graph-only pipeline exploiting that structure beat COLMAP on speed but never on quality. Causes include noisy GPS scale, independently scaled sub-maps, and barometric (noisy) altitude on consumer drones.
- **Why it matters:** It is a candid industry answer to "can we skip SfM for drone splats?" The answer is no: keep bundle adjustment (COLMAP 4.2's global mapper, formerly GLOMAP), and don't trust Mini barometric altitude as metric truth.
- **Link:** https://doi.org/10.48550/arXiv.2610.14090
- **Implementation note:** Use GPS/EXIF only as priors in COLMAP. Get metric scale and vertical datum by aligning the sparse model to BC LiDAR (ICP on SfM points vs a DSM subset in Open3D or CloudCompare), not from drone altitude.

### 10. Sparse Gaussian Splatting with Fixed Cardinality and Frozen Growth for UAV Scene Reconstruction
### 10. Sparse Gaussian Splatting with Fixed Cardinality and Frozen Growth for UAV Scene Reconstruction (SGDF = Structured Gaussian Dropout and Frozen Growth)
- **Summary:** Fixed Cardinality turns a dropout rate (p = 0.06) into an exact per-step deactivation count. RISK-A scoring plus a protected set chooses which primitives to deactivate, with tier weights 1 : 0.5 : 0.25. Frozen Growth stops all densification and pruning at about 10% of the structural horizon (iteration 1500 of 16k for 32 views); after that only continuous parameters train. Tests covered 6 scenes (3 self-collected DJI Mavic 4 Pro videos at nadir, 45° and horizontal, plus Mill19, AeroGrid100 and UAVScenes) at **only 16/32/48 training views and low resolution** (480×270 to 1224×1024). Mean PSNR rose 0.655 dB over 3DGS (+1.17 / +0.48 / +0.31 dB at 16 / 32 / 48 views), so the gain shrinks with more views. On AeroGrid100-32 the model was about 233k primitives versus 5.4–6.3 M for configurations without FC/FG, with 71% less training time. The setup was COLMAP 3.12 + PyTorch 1.12 on an RTX 3090.
- **Why it matters:** Primitive budgets matter for web delivery. **Correction vs the abstract-only version:** the '15.6% lower LiDAR depth RMSE' is Full SGDF vs its own FG-only ablation. Against plain 3DGS, SGDF depth was *slightly worse* (RMSE 2.48 vs 2.39), and SfM-MVS beat both (1.35). So SGDF is a compactness and appearance method for sparse views, not a geometry upgrade. With a dense Mini 5 Pro capture (hundreds of frames) the gains are likely small.
- **Link:** https://doi.org/10.3390/rs18213698
- **Implementation note:** For Kaslo splats, the practical takeaway is 'stop densifying early and cap the count'. Try gsplat's MCMC strategy (cap_max) or early densify-stop first, and measure depth against BC LiDAR projected into the cameras (their camera-z and harmonic-depth RMSE / AbsRel / δ<1.25 protocol is a good evaluation template). Keep an MVS or LiDAR mesh for geometry. No public code was found, and their self-collected datasets are not released.

### Also noted (3DGS)
- **UrbanQGS.** Cheng Y. et al., *ISPRS J. Photogramm. Remote Sens.* (15 Oct 2026), https://doi.org/10.1016/j.isprsjprs.2026.09.044 (OA per OpenAlex). Quadratic Gaussians with curvature-consistency for city-scale UAV surface reconstruction; fills weak-texture planar holes such as roofs and water edges.
- **STARS-GS.** Li B. et al., arXiv 2609.03447 (3 Sep 2026), https://doi.org/10.48550/arXiv.2609.03447. Structure-aware regularized 3DGS for large-scale aerial surface reconstruction (geometry, not just appearance).
- **Structure, Not Just Magnitude, Drives the Damage from Misprojected LiDAR Depth Supervision in 3DGS.** Zhao Y. et al., Zenodo dataset (24 Sep 2026), https://doi.org/10.5281/zenodo.22930374. Evidence that **misaligned LiDAR depth priors actively hurt 3DGS**, so co-register BC LiDAR to the SfM frame before using it as depth supervision.
- **Large-scale reconstruction via LiDAR–inertial–visual Gaussian Splatting.** Li Z., Wang Y., Dong Z. et al., *J. Vis. Commun. Image Represent.* (journal pre-proof, accepted 22 Oct 2026), https://doi.org/10.1016/j.jvcir.2026.105015. **Paywalled; full text read (pre-proof).** The pipeline:
  - LIV-SLAM poses;
  - occlusion-aware *colourised* LiDAR points as the Gaussian initialisation;
  - a hybrid loss of photometric, colour-gradient, depth and depth-gradient terms.

  Key practical finding: **initialising 3DGS from raw LiDAR alone can *lower* rendering scores**; colourisation plus hybrid supervision recovers the loss and gives only modest gains. The data are available on request only.
- **Reliability-aware LiDAR Gaussian splatting SLAM for large-scale mapping.** Yuan X. et al., *Computers & Graphics* 141:104779 (2026), https://doi.org/10.1016/j.cag.2026.104779. **Paywalled; full text read.** The method:
  - uses ICP registration confidence to adapt the covariance of auxiliary pose observations in an error-state Kalman filter (ESKF);
  - uses LiDAR intensity in point uncertainty and plane association;
  - optimises Gaussians locally under fixed LiDAR position and covariance priors.

  Evaluated on SubT-MRS and R3LIVE (ground and handheld, not aerial). Data are available on request. It matters only if we ever run a LiDAR payload.
- **GS-Calib: targetless LiDAR–camera calibration via adaptive dense 3DGS.** Sun W., Meng Y. et al., *Automation in Construction* 192:107222 (2026), https://doi.org/10.1016/j.autcon.2026.107222. **Paywalled; full text read.** The method:
  - builds the LiDAR map with LiDAR–IMU SLAM plus loop closure;
  - runs SfM on the images, fixes the scale, and builds a dense 3DGS;
  - registers the two clouds across modalities.

  Mean reprojection error was 0.95 px on construction sites. **Code: https://github.com/YunzhuMeng/GS_Calib** (repo exists per GitHub API; last push 5 Mar 2026 UTC). The approach is adaptable to aligning a Mini 5 Pro splat with BC LiDAR.
- **Gaussian-LIC2: LiDAR-Inertial-Camera Gaussian Splatting SLAM.** Lang X. et al., *IJRR* (14 Oct 2026), https://doi.org/10.1177/02783649261479363 (OA via arXiv 2507.04004).

---

## New tools / libraries worth tracking
Versions and dates are from the GitHub Releases, PyPI and CRAN APIs, read 31 Oct 2026 (UTC dates).

| Tool | Latest | Date | What's relevant |
|---|---|---|---|
| **Open3D** | v0.20.0 | 2026-09-16 | **New: renders 3D Gaussian splats** (PLY / .splat / compressed SPZ) in interactive and offscreen views, composited with meshes using correct depth occlusion, plus depth output. You can show a Kaslo splat over a LiDAR mesh or DEM in one scene and render depth for clearance checks. `pip install open3d==0.20.0` |
| **COLMAP** | 4.2.0 / 4.2.1 | 2026-09-01 / 09-29 | GLOMAP is now built in as the "global" mapper (the GLOMAP repo is marked deprecated). Also new: multi-component global mapping, hierarchical mapper in pycolmap, LoMa learned features (ONNX), a local browser viewer, and optional DEGENSAC for plane-dominated scenes (nadir grids over flat ground and water). |
| **PX4** | v1.18.0-rc1 | 2026-09-10 | Fixes: stale terrain-hold state reset (#28231) and range-height fusion timeouts (#28283). The 1.18 notes add a Gazebo ridge world for testing terrain following with a 1D lidar (#27600) and a Sony AS-DT1 distance-sensor driver. |
| **ArduPilot Plane** | 4.7.2 | stable 11 Oct 2026 | 4.7.2: optical-flow terrain scale-height sign fix. 4.7.0 series: terrain failsafe when a mission terrain altitude can't be retrieved (PR 32943); fence altitude above terrain for Plane and Copter (PR 31619). |
| **OMPL** | 2.0.2 | 2026-08-14 | Path-cost fix for `ompl::control` planners; costs can be a joint function of control and state, which lets you add terrain/energy costs to kinodynamic planners. |
| **lidR** | 4.3.3 (CRAN) | 2026-09-15 | Re-upload only. 4.3.0 (Apr 2026) added `ptd()` progressive TIN ground classification and spike-free CHMs. |
| **CloudCompare** | v2.14.beta / beta2 | 2026-09-28 / 10-07 | First 2.14 betas; the release notes say only "early beta". |
| **PDAL** | 2.10.2 (python-pdal 3.5.5) | 2026-06-12 (2026-07-31) | No release in the window. |
| **laspy** | 2.7.0 | 2026-01-14 | No release in the window. |
| **WhiteboxTools** | v2.4.0 (GitHub); whitebox-workflows 2.0.6 (PyPI) | 2024-05-22; 2026-06-14 | No release in the window. |
| **gsplat** | 1.5.3 | 2025-07-04 | No new release, but it remains the reference trainer (MCMC cap_max, depth loss). |
| **nerfstudio** | 1.1.5 | 2024-11-11 | Stale releases; use gsplat directly. |
| **3dgs-deblur** (SpectacularAI) | code for Seiskari et al. 2024 | — | Motion-blur and rolling-shutter-aware 3DGS: https://github.com/SpectacularAI/3dgs-deblur |
| **Artemis Viewer** | Zenodo record | 2026-09-08 | GPU LiDAR/DEM desktop viewer with PDAL-driven classification and multi-tile DEMs: https://doi.org/10.5281/zenodo.22309260 (not tested). |

**BC data:** LidarBC portal https://lidar.gov.bc.ca/ and its download discovery page https://lidar.gov.bc.ca/pages/download-discovery both returned HTTP 200 from the box on 31 Oct. So did the BC objectstore https://nrs.objectstore.gov.bc.ca/gdwuts/. Per LESSONS.md, www2.gov.bc.ca (GeoBC catalogue pages) is blocked from datacenter IPs, so fetch those from the laptop.

---

## Capture settings checklist (DJI Mini 5 Pro → 3DGS + BC LiDAR)
Every number is tagged with its source. **[D]** marks my own arithmetic from the cited spec.

**Camera hardware (DJI spec page, https://www.dji.com/mini-5-pro/specs, read 31 Oct 2026):**
- 1-inch CMOS, 50 MP; 24 mm equivalent; FOV 84°; fixed f/1.8; focus 0.5 m to ∞.
- Shutter speed 1/8000–2 s. Photo ISO 100–6400 (12 MP) or 100–3200 (50 MP). JPEG/DNG.
- Timed shot interval: minimum **2 s at 12 MP** and **5 s at 50 MP**.
- Gimbal tilt controllable from −90° to +55°, so 45° and 70° obliques are possible. Maximum wind resistance 12 m/s.
- It also has a forward-facing LiDAR (0.5–25 m) for obstacle sensing.
- **Shutter type:** the spec page lists no mechanical shutter. Plan as if it uses an electronic (rolling) readout; this is an inference, not a DJI statement. Rolling shutter and motion blur degrade 3DGS, and they can be modelled in training (Seiskari et al. 2024, https://doi.org/10.48550/arXiv.2403.13327, code above).

**Flight geometry:**
- Overlap: a published 3DGS/LiDAR aerial benchmark flew **80% forward / 60% side, 120 m AGL, 8 m/s, 1 Hz trigger, nadir + four 45° obliques** (SkyLume, Li Z. et al., ECCV 2026, https://doi.org/10.48550/arXiv.2512.14200). That was a 5-camera rig. A single-camera Mini needs separate nadir and oblique passes, and I found no source this pull that gives a single-camera side overlap, so treat your 75–85% figure as a working assumption to test.
- Orbits: exterior splat capture practice is **multiple overlapping orbits at stepped altitudes, plus some vertical ascents** (Palanisamy et al. 2026, item 9).
- Coverage: aim for **k-coverage at a GSD bound** rather than overlap alone (item 6). Even out view distribution, because imbalance degrades large-scale 3DGS (item 8).
- **[D] Interval-limited speed.** Taking 84° as the diagonal FOV of a 4:3 frame, the short-side footprint is about 1.08 × AGL. For 80% forward overlap with the short side along track and a 2 s interval (12 MP), maximum speed is about **4.3 m/s at 40 m, 6.5 m/s at 60 m and 8.6 m/s at 80 m**. With 50 MP at 5 s it is about **1.7 / 2.6 / 3.5 m/s**.
- **[D] GSD at 60 m AGL:** about 2.2 cm/px at 12 MP (assuming 4000 px wide) and about 1.1 cm/px at 50 MP (8192 px wide, from DJI's 8192×6144 maximum image size).
- **[D] Blur:** at 6.5 m/s and 1/1000 s the drone moves about 6.5 mm per exposure, roughly 0.3 px at 2.2 cm GSD, so 1/1000 s or faster is enough at these speeds.

**Exposure and lighting:**
- Keep exposure and white balance fixed and fly the same time window. Illumination change across times of day causes colour artefacts and geometry errors in 3DGS (SkyLume). SkyLume's survey camera used fixed aperture (about f/5.6) and ISO 800–1600 with a 1 s minimum interval. The Mini's aperture is fixed at f/1.8, so only shutter and ISO are adjustable.
- I found no peer-reviewed source this pull for an ISO 100–400 rule. It is reasonable given the spec's ISO floor of 100, but unsourced.

**LiDAR fusion:**
- Align before supervising. Misprojected LiDAR depth actively damages 3DGS (Zhao et al. 2026 dataset, https://doi.org/10.5281/zenodo.22930374).
- Under forest canopy, LiDAR DTMs beat SfM (item 4), so keep BC LiDAR as the terrain truth and use splats for appearance and near-field obstacles.
- Don't rely on drone barometric altitude for scale or datum (item 9).
- If you initialise splats from BC LiDAR points, colourise them from the imagery and keep a photometric-gradient/depth hybrid loss. Raw LiDAR initialisation alone lowered rendering quality (Li Z. et al. 2026, JVCIR pre-proof, https://doi.org/10.1016/j.jvcir.2026.105015).
- For geometry, a compact splat is not a depth upgrade: in SGDF's LiDAR check, SfM-MVS depth RMSE was 1.35 vs 2.39 for 3DGS (item 10). Keep LiDAR or MVS for surfaces.

---

## Practical next steps
1. **DEM confidence COG.** Build the PDAL ground-density raster (1 m cells, grid origin offset per the periodicity paper) plus slope and TRI, then inflate clearance buffers using the slope-class RMSE from item 3. Treat that RMSE as an internal-difference lower bound and add the tile's stated vertical accuracy. Publish it as a STAC asset for the Kaslo tiles.
2. **Spline-and-certify in the A* planner.** Add bidirectional A* with decaying heuristic inflation (item 2), the lexicographic feasibility-first comparator, and item 1's interval-arithmetic certifier over DEM cell maxima (0.5 m prescreen → bisection), with pitch and turn-radius checks against Mini limits.
3. **Capture planner v0.** Voxelise the LiDAR DSM around a Kaslo target and run the GSD-bounded greedy k-cover (item 6). Emit a nadir grid plus 45° and 70° oblique orbits at stepped altitudes, with speed capped by the 2 s interval ([D] table).
4. **SfM/3DGS stack.** Use COLMAP 4.2 global mapper → gsplat (MCMC with a fixed cap) → ICP-align to BC LiDAR → visualise the splat with the DEM mesh in Open3D 0.20.
5. **Splat-as-obstacle layer.** Score second-pass waypoints against the splat with a BVH over Gaussian bounding boxes (AirSplan idea, item 7). A valid probability bound needs a normalised-3DGS retrain, and AirSplan is only validated in simulation.
6. **Try GS-Calib** (https://github.com/YunzhuMeng/GS_Calib) or the ICP route for registering a Kaslo SfM/splat to BC LiDAR.

---

## Paywalled / worth a full-text pull (for the UBC library bot)
Status as of 1 Nov 2026:
- **Outstanding:** 10.1117/1.JRS.20.044502, RGFNet ALS ground filtering (SPIE JARS). Paywalled; the library pull failed with a 503, so retry.
- **Retrieved and read** (PDFs in this folder):
  - 10.1016/j.optlastec.2026.116767
  - 10.1016/j.jvcir.2026.105015 (pre-proof)
  - 10.1016/j.cag.2026.104779
  - 10.1016/j.autcon.2026.107222
  - 10.3390/drones10090701
  - 10.3390/a19110945
  - 10.3390/rs18213698
  - 10.1186/s13595-026-01371-5
  - 10.53030/tjags.2011590
  - arXiv 2609.21226
- **Optional next pull:** 10.1080/02827581.2026.2715106 (item 4, OA per OpenAlex, still abstract-only).
