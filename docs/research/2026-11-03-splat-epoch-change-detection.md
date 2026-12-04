# Epoch-to-epoch change detection on Gaussian splats and radiance fields, for Kaslo construction-progress monitoring

*LiDAR Aviation Research Digest, compiled 2026-11-03 (PT) for Lucas Crawford. This is read-only research: nothing in flypath or anywhere external was changed.*
*Sourcing: every item below was opened this session through the arXiv API or abstract page, the Crossref or OpenAlex record, the project page, the vendor page, or GitHub. Anything I didn't open, or any venue taken from memory, is marked **unverified**.*
*Related brief: `2026-10-31-construction-height-brief.md` already covers LiDAR and Planet DSM differencing (P1–P3, cut volume = Σ negative Δz × cell area). This digest doesn't repeat it. GoPro GPMF and COLMAP georeferencing are handled in a separate task and are out of scope here.*

---

## Short answers

**Q1. How is change detected on splats or NeRFs?** It's done in two main ways, and the field is moving from the first to the second.
1. **Render-then-compare.** You render the "before" model from the "after" camera poses, compare images or features (SAM masks, DINO features), and lift the 2D change masks back into 3D. Examples: 3DGS-CD (2024), C-NeRF (2023), MV3DCD (CVPR 2025), O-SCD and O-SCD++ (CVPR 2026 and Oct 2026), Gaussian Difference (ICASSP 2025).
2. **Primitive-space comparison.** You compare the Gaussians themselves (position, covariance, colour). Examples: GS-Diff (May 2026) and GS-Pool (Oct 2026). The key point is that two independent 3DGS runs never put Gaussians in the same places, even where nothing changed. GS-Diff measured naive Euclidean nearest-neighbour matching at **0.110 mIoU on PASLCD**, against 0.644 once anisotropic "drift" and Fisher-information observability are modelled. Raw splat-to-splat nearest neighbour is therefore not a usable baseline.

A third route goes through derived geometry: mesh, depth, DSM or occupancy from geometric splats (2DGS, GOF, PGSR, SuGaR), followed by classical point-cloud change methods (C2C, M3C2, Siamese KPConv, py4dgeo). For aerial earthworks and structures this is the most mature and most metric route.

**Q2. Which 4D or continual methods suit weeks-to-months epochs?** None of them fits this case out of the box.
- **Continual update methods** (CL-Splats ICCV 2025, GaussianUpdate ICCV 2025, LT-Gaussian IV 2025, CLNeRF ICCV 2023, Gaussian Mapping for Evolving Scenes) update one model with each new capture and localize the changed region. They suit keeping one "current site" splat with a change mask per epoch.
- **Appearance models** (NeRF-W, WildGaussians NeurIPS 2024, SWAG, GS-W) absorb lighting and weather differences per image.
- **Time-varying models** (Neural Scene Chronology CVPR 2023, Gaussian Time Machine) separate discrete, sporadic changes from appearance across months or years.
- **Dynamic and 4D methods** (deformation fields, for continuous motion) are the wrong prior for a static scene that changes between visits.

Recommendation: build **one independent geometric 3DGS per epoch** in a shared ENU frame, with gsplat appearance compensation turned on. Treat CL-Splats-style local updating as an optional later step.

**Q3. Which practical approach should flypath use?** In priority order for Kaslo:
1. **DSM differencing (DoD)** of a geometric-splat DSM against the provincial 1 m LiDAR DEM and against the previous epoch. It's cheap and metric, it gives cut/fill volumes, and lighting doesn't affect geometry.
2. **M3C2 on points sampled from the splat surfaces** (py4dgeo or CloudCompare). This handles walls and vertical faces with a confidence interval (level of detection) for each point.
3. **Voxel occupancy differencing** (for example at 10–20 cm) for added or removed volume, such as framing or stockpiles.
4. **Mesh C2M or Hausdorff distance** (2DGS/PGSR/GOF meshes) for QA against a design envelope.
5. **Semantic layers per Gaussian** (DINOv2/DINOv3 or CLIP distilled the way Feature 3DGS or LangSplat do it, or GS-Pool's SAM2 object pools). These are optional, for labelling what changed (for example "formwork" or "roof sheathing") rather than detecting change.

**Registration matters more than the choice of method.** Every 3DGS change-detection paper assumes poses in a common frame. GS-Pool reports a −3.3% mIoU cost when a new capture is registered into fixed reference poses rather than co-optimized. My plan: georeference with GPS/RTK and GCPs, then fine-align with ICP on stable terrain (roads, bedrock, existing roofs) against the LiDAR DEM, all in ENU.

**Main sources of false positives:**
- Lighting and shadows baked into DC colour. GS-Pool still flags about 1.03% of pixels on relit scenes that didn't change, and PlenoCI (Sept 2026) targets view-dependence directly.
- Floaters and under-observed regions. GS-Diff uses FIM observability weighting for this.
- Vegetation and seasonal snow.
- Uneven coverage between epochs.

Mitigations: mask out vegetation, require geometric change above the M3C2 level of detection, and enable appearance embeddings or bilateral grids. gsplat's `simple_trainer.py` has an `app_opt`, `bilateral_grid` and `ppisp` post-processing; I verified this on GitHub.

**Q4. What's the state of the art in AEC progress monitoring?**
- **Research** has moved from D4AR (Golparvar-Fard 2009–2015: SfM of daily photos registered to 4D BIM, earned value, traffic-light views) and Bosché's scan-vs-BIM object recognition (2010, 2015), to fused point cloud, semantic and computer-vision pipelines (Braun, Tuttas, Borrmann & Stilla 2020). There are now first NeRF and 3DGS versions: Jeon et al. 2025 (NeRF + BIM), BIM-Align ISARC 2026, the ISMAR 2025 drone timelapse 3DGS, and GEMA 2026.
- **Commercial tools** (Buildots, OpenSpace Track, Doxel) report percent complete per element or trade from 360 and drone captures. **OpenSpace explicitly states "no BIM required"**: it uses a spreadsheet task breakdown of components per trade and phase. **Doxel** classifies more than 85 construction stages.
- **Percent complete without a BIM model** comes in two forms:
  - (a) **Stage classification**: a checklist of stages (excavation → footings → foundation walls → backfill → framing → sheathing → roof → windows and doors → cladding), each detected from the splat, orthophoto or 360 view and weighted by cost.
  - (b) **Volumetric fill against a design envelope**: extrude the permit-drawing footprint and heights into a voxel envelope, then report percent complete as filled voxels inside the envelope. Track cut/fill against the design grade separately.
- **SkySat** can provide coarse change between drone epochs. It offers 50 cm ortho and tri-stereo DEMs with about 2 m posting and roughly 1–2 m relative / 2–3 m absolute vertical accuracy (Bhushan et al. 2021). That's enough to flag earthworks or a new roof, but not framing progress. Caution: Planet's docs say Northern Hemisphere tasking drops from about **November through February** because of the 20° minimum solar elevation, so expect a winter gap over Kaslo.

---

## Entries

### A. Change detection on 3DGS and NeRF

**A1. From Pixels to Primitives: Scene Change Detection in 3D Gaussian Splatting (GS-Diff).** C. J. Galappaththige, J. Lai, T. Patten, D. Dansereau, N. Suenderhauf, D. Miller. 2026 (arXiv preprint, May 8).
- *Summary:* GS-Diff compares two independently trained 3DGS reconstructions directly in primitive space (position, covariance, DC colour). It models anisotropic reconstruction drift from nearest-neighbour offset statistics and weights evidence by Fisher-information observability, and it separates structural change from surface change. On PASLCD it scores 0.644 mIoU against 0.552 for O-SCD, while naive Euclidean nearest neighbour reaches only 0.110.
- *Why it matters:* It is the best evidence on whether "nearest-neighbour splat matching" works (it doesn't, without drift modelling). It is also the closest thing to a principled splat-native differencer.
- *Link:* arXiv:2605.07203, https://arxiv.org/abs/2605.07203, project page https://chumsy0725.github.io/GS-DIFF/
- *Implementation note:* Code is "released upon acceptance", so it is **not yet available**. It needs COLMAP poses in a common frame and uses PGSR reconstructions on an RTX 4090. Lighting baked into DC colour is a known limitation.

**A2. GS-Pool: Object-Level Change Detection in 3D Gaussian Splatting.** B. Keren-Gil, J. Gain, P. Marais (Univ. Cape Town). 2026 (arXiv preprint, Oct 5).
- *Summary:* GS-Pool pools Gaussians into objects using SAM2 masks. It scores change per object by combining GS-Diff-style kernels, distilled DINOv3 features and a "photographic carrier" (the training loss against the other visit's photos). It reports PASLCD mIoU/F1 of 0.751/0.846 and 0.855 mIoU on CL-Splats real scenes, at about 2–6 minutes per pair on an RTX 4090.
- *Why it matters:* It is the current state of the art for object-level splat change detection. It also quantifies two things that matter here: the anchored-frame registration penalty (−3.3% for FastPGSR) and lighting-only false alarms (about 1.03% of pixels).
- *Link:* arXiv:2610.06688, https://arxiv.org/abs/2610.06688
- *Implementation note:* Its object granularity suits "did the garage slab appear?" Code release status is **unverified**.

**A3. 3DGS-CD: 3D Gaussian Splatting-based Change Detection for Physical Object Rearrangement.** Z. Lu, J. Ye, J. Leonard. 2024 (arXiv). The venue, IEEE RA-L 10(3):2662–2669 (2025), comes from GS-Pool's reference list only.
- *Summary:* 3DGS-CD renders the pre-change 3DGS from the post-change views and compares the renders with EfficientSAM masks to find moved, added or removed objects. It works from sparse post-change images, as few as one.
- *Why it matters:* It is a cheap baseline for "quick phone or drone check" epochs with few images.
- *Link:* arXiv:2411.03706
- *Implementation note:* It was designed for tabletop or indoor rearrangement and assumes the same lighting.

**A4. Multi-View Pose-Agnostic Change Localization with Zero Labels (MV3DCD).** C. J. Galappaththige, J. Lai, L. Windrim, D. Dansereau, N. Suenderhauf, D. Miller. CVPR 2025.
- *Summary:* MV3DCD learns an extra "change channel" in 3DGS from multi-view feature and SSIM change masks, needing as few as 5 post-change images. It also introduces PASLCD, a set of 10 indoor/outdoor scenes each captured under the same and different lighting.
- *Why it matters:* PASLCD is the benchmark everyone now reports on, and its lighting-varied split is the closest proxy for drone epochs taken weeks apart.
- *Link:* arXiv:2412.03911
- *Implementation note:* It needs registered poses. The scenes are object-scale, not aerial.

**A5. Changes in Real Time: Online Scene Change Detection with Multi-View Fusion (O-SCD)** (CVPR 2026, arXiv:2511.12370), and **O-SCD++: Replay-Free Online Scene Change Detection via Recursive Evidence Fusion** (arXiv:2610.24462, Oct 17, 2026). Galappaththige, Lai, Windrim, (Patten), Dansereau, Suenderhauf, Miller.
- *Summary:* Online change detection that fuses multi-view evidence frame by frame at more than 10 FPS against a 3DGS reference. O-SCD++ removes image replay.
- *Why it matters:* This is the right family for live or near-live walk-throughs against a site reference, for example during GoPro 360 capture.
- *Link:* https://chumsy0725.github.io/O-SCD/
- *Implementation note:* Optional and future; it isn't needed for batch drone epochs.

**A6. C-NERF: Representing Scene Changes as Directional Consistency Difference-based NeRF.** R. Huang, B. Jiang, Q. Zhao, W. Wang, Y. Zhang, Q. Guo. 2023 (arXiv; venue **unverified**).
- *Summary:* C-NERF aligns two NeRFs and detects change through a direction-consistency difference across views, which suppresses differences that appear only from certain viewpoints.
- *Why it matters:* It is an early, principled way to suppress view-dependent false positives.
- *Link:* arXiv:2312.02751
- *Implementation note:* NeRF-based and slow, so it is historical context only.

**A7. Gaussian Difference: Find Any Change Instance in 3D Scenes.** B. Jiang, R. Huang, Q. Zhao, Y. Zhang. ICASSP 2025 (per the arXiv comment).
- *Summary:* It embeds both image sets into 4D Gaussians, renders two coherent sequences, and compares instance IDs to find changes without consistent poses or uniform lighting.
- *Why it matters:* It claims robustness to uncontrolled lighting, which is our main false-positive source.
- *Link:* arXiv:2502.16941
- *Implementation note:* Abstract read only. Robustness on aerial scenes is **unverified**.

**A8. PlenoCI: Plenoptic CharacterIstics for View Dependence Aware Change Classification.** J. Lai, C. J. Galappaththige, N. Suenderhauf, D. Miller, D. G. Dansereau. 2026 (arXiv preprint, Sept 24).
- *Summary:* PlenoCI derives closed-form plenoptic derivatives from 3DGS to build a feature that captures view-dependent behaviour while ignoring Lambertian texture. It aims to classify changes when independently optimized reconstructions differ even in unchanged regions.
- *Why it matters:* It is aimed squarely at false positives from specular or glinting surfaces such as metal roofing, wet surfaces and windows.
- *Link:* arXiv:2609.28930
- *Implementation note:* Abstract only. Also-noted.

**A9. Learning from Automatic 3DGS Edits for Online Bayesian Scene Change Detection.** C. Zhu, S. Julier. 2026 (arXiv, Oct 20).
- *Summary:* It trains change detectors on synthetic edits made automatically to 3DGS scenes and applies Bayesian online fusion.
- *Why it matters:* Synthetic edits are a possible way to make labelled Kaslo training pairs.
- *Link:* arXiv:2610.28490
- *Implementation note:* Also-noted.

**A10. Predictive Photometric Uncertainty in Gaussian Splatting for Novel View Synthesis.** Galappaththige, Gottwald, Stehr, Heinert, Suenderhauf, Miller, Rottmann. ECCV 2026 (per the arXiv comment).
- *Summary:* It predicts per-pixel photometric uncertainty for 3DGS renders.
- *Why it matters:* Uncertainty can be used to mask out floaters and poorly observed areas before differencing.
- *Link:* arXiv:2603.22786
- *Implementation note:* Also-noted.

### B. Continual, appearance-varying and time-varying models

**B1. CL-Splats: Continual Learning of Gaussian Splatting with Local Optimization.** J. Ackermann, J. Kulhanek, S. Cai, H. Xu, M. Pollefeys, G. Wetzstein, L. Guibas, S. Peng. ICCV 2025.
- *Summary:* CL-Splats updates an existing 3DGS from sparse new captures. A change-detection module localizes the changed regions, and only those Gaussians are re-optimized.
- *Why it matters:* It is the cleanest pattern for keeping one "current Kaslo site" model with a change mask per epoch. Its real scenes are used as a benchmark by GS-Pool.
- *Link:* arXiv:2506.21117, https://cl-splats.github.io
- *Implementation note:* It assumes a shared pose frame. Robustness to month-scale lighting change is **unverified**.

**B2. GaussianUpdate: Continual 3D Gaussian Splatting Update for Changing Environments.** L. Zeng, B. Zhao, J. Hu, X. Shen, Z. Dang, H. Bao, Z. Cui. ICCV 2025.
- *Summary:* A continual 3DGS update method for environments that change over time (from the abstract and title; I didn't check the mechanism in detail).
- *Why it matters:* It is an alternative to CL-Splats when old-epoch photos shouldn't be retained.
- *Link:* arXiv:2508.08867
- *Implementation note:* Optional.

**B3. LT-Gaussian: Long-Term Map Update Using 3D Gaussian Splatting for Autonomous Driving.** L. Cheng, Z. Qi, Z. Zhou, C. Lu, G. Xiong. IEEE IV 2025.
- *Summary:* A long-term 3DGS map update for driving scenes: the old map is refreshed with new captures rather than rebuilt (from the abstract and title; mechanism details not checked).
- *Why it matters:* It is long-term, outdoor and large-scale, which is closer to our setting than tabletop benchmarks.
- *Link:* arXiv:2508.01704
- *Implementation note:* Its driving and LiDAR inputs differ from ours, but the targeted-update logic carries over.

**B4. Gaussian Mapping for Evolving Scenes.** V. Yugay, T. Kersten, L. Carlone, T. Gevers, M. R. Oswald, L. Schmid. 2025 (arXiv). The venue, CVPR 2026, comes from GS-Pool's references only.
- *Summary:* A dynamic scene-adaptation mechanism that keeps a 3DGS map current under long-term change that happens out of view.
- *Why it matters:* "Long-term dynamics" is exactly the construction-epoch problem.
- *Link:* arXiv:2506.06909
- *Implementation note:* It is SLAM-oriented. Also-noted.

**B5. CLNeRF: Continual Learning Meets NeRF.** Z. Cai, M. Mueller. ICCV 2023.
- *Summary:* Continual learning applied to NeRF for scenes that change over time. It introduces the World Across Time (WAT) dataset.
- *Why it matters:* WAT is a test set for appearance plus structural change over time.
- *Link:* arXiv:2308.14816
- *Implementation note:* Context only.

**B6. NeRF in the Wild.** R. Martin-Brualla, N. Radwan, M. S. M. Sajjadi, J. T. Barron, A. Dosovitskiy, D. Duckworth. 2020 (arXiv). The venue, CVPR 2021, is from memory and **unverified**.
- *Summary:* It introduced per-image appearance and transient embeddings so a NeRF can handle unconstrained photo collections.
- *Why it matters:* This is the origin of the appearance-embedding idea that absorbs lighting.
- *Link:* arXiv:2008.02268
- *Implementation note:* gsplat's `app_opt` uses the same concept.

**B7. WildGaussians: 3D Gaussian Splatting in the Wild.** J. Kulhanek, S. Peng, Z. Kukelova, M. Pollefeys, T. Sattler. NeurIPS 2024.
- *Summary:* It adds appearance modelling (DINO-based) and uncertainty-based handling of transient objects to 3DGS.
- *Why it matters:* It is a strong option for absorbing sun-angle and weather differences between Kaslo epochs.
- *Link:* arXiv:2407.08447, https://wild-gaussians.github.io/
- *Implementation note:* It uses its own trainer. Trying gsplat `app_opt` or `bilateral_grid` first is cheaper.

**B8. SWAG: Splatting in the Wild images with Appearance-conditioned Gaussians.** H. Dahmani, M. Bennehar, N. Piasco, L. Roldao, D. Tsishkou. 2024 (arXiv; venue **unverified**).
- *Summary:* Each Gaussian's colour is conditioned on a per-image appearance embedding, and transient Gaussians are learned.
- *Link:* arXiv:2403.10427
- *Implementation note:* Alternative to B7.

**B9. Gaussian in the Wild (GS-W).** D. Zhang, C. Wang, W. Wang, P. Li, M. Qin, H. Wang. 2024 (arXiv; venue **unverified**).
- *Summary:* Gaussians carry intrinsic and dynamic appearance features to handle varying images.
- *Link:* arXiv:2403.15704
- *Implementation note:* Alternative to B7.

**B10. NeRF On-the-go: Exploiting Uncertainty for Distractor-free NeRFs in the Wild.** W. Ren, Z. Zhu, B. Sun, J. Chen, M. Pollefeys, S. Peng. CVPR 2024.
- *Summary:* It uses DINOv2-based uncertainty to down-weight distractors such as people and vehicles.
- *Why it matters:* Construction sites have trucks, workers and tarps that shouldn't register as progress.
- *Link:* arXiv:2405.18715
- *Implementation note:* Optional masking idea.

**B11. Neural Scene Chronology.** H. Lin, Q. Wang, R. Cai, S. Peng, H. Averbuch-Elor, X. Zhou, N. Snavely. CVPR 2023.
- *Summary:* It reconstructs a time-varying model from internet photos taken over years. Discrete, sporadic content changes are separated from per-image illumination using a step-function time encoding.
- *Why it matters:* A step function is the right prior for construction, where elements appear between epochs and then stay.
- *Link:* arXiv:2306.07970, https://zju3dv.github.io/neusc/
- *Implementation note:* NeRF-based and heavy. Use it as a concept for a later "single 4D model of all epochs".

**B12. Gaussian Time Machine: A Real-Time Rendering Methodology for Time-Variant Appearances.** L. Shen, H. N. Chow, L. Wang, T. Zhang, M. Wang, Y. Han. 2024 (arXiv).
- *Summary:* Real-time 3DGS rendering of appearance that varies over time, such as weather and lighting (mechanism details not checked).
- *Link:* arXiv:2405.13694
- *Implementation note:* Also-noted.

### C. Geometry extraction and semantics per Gaussian

**C1. 2D Gaussian Splatting for Geometrically Accurate Radiance Fields (2DGS).** B. Huang, Z. Yu, A. Chen, A. Geiger, S. Gao. SIGGRAPH 2024.
- *Summary:* It collapses 3D Gaussians into oriented 2D disks with depth-distortion and normal-consistency losses, giving accurate surfaces and TSDF meshes.
- *Why it matters:* It gives a metric DSM and mesh per epoch, and gsplat already ships `simple_trainer_2dgs.py` (checked on GitHub), so it fits flypath with little friction.
- *Link:* arXiv:2403.17888, DOI 10.1145/3641519.3657428
- *Implementation note:* **First choice** for `epoch_dsm.py`.

**C2. PGSR: Planar-based Gaussian Splatting for Efficient and High-Fidelity Surface Reconstruction.** D. Chen, H. Li, W. Ye, et al., H. Bao. IEEE TVCG 2024/25.
- *Summary:* Planar Gaussians with unbiased depth, plus single-view and multi-view geometric consistency, for high-fidelity surfaces.
- *Why it matters:* Both GS-Diff and GS-Pool use PGSR or FastPGSR reconstructions, and the planar prior suits slabs, walls and roofs.
- *Link:* arXiv:2406.06521, DOI 10.1109/TVCG.2024.3494046
- *Implementation note:* It uses its own repo, outside gsplat. Second choice.

**C3. Gaussian Opacity Fields (GOF).** Z. Yu, T. Sattler, A. Geiger. 2024 (arXiv; venue **unverified**).
- *Summary:* Surfaces are extracted as level sets of a Gaussian opacity field, with adaptive tetrahedral meshing for unbounded scenes.
- *Link:* arXiv:2404.10772
- *Implementation note:* Good for unbounded outdoor scenes. **Spherical-GOF** (arXiv:2603.08503, IROS 2026; code "will be released") adapts it to panoramas, which is relevant to the GoPro Max 360.

**C4. SuGaR: Surface-Aligned Gaussian Splatting for Efficient 3D Mesh Reconstruction.** A. Guédon, V. Lepetit. CVPR 2024.
- *Summary:* It regularizes Gaussians to lie on surfaces and extracts a Poisson mesh.
- *Link:* arXiv:2311.12775
- *Implementation note:* Older than the alternatives and usually less accurate than 2DGS, GOF or PGSR. Context only.

**C5. Feature 3DGS: Supercharging 3D Gaussian Splatting to Enable Distilled Feature Fields.** S. Zhou, H. Chang, S. Jiang, Z. Fan, Z. Zhu, D. Xu, et al. CVPR 2024.
- *Summary:* It distils 2D foundation-model features (such as SAM, CLIP or LSeg) into per-Gaussian feature vectors.
- *Why it matters:* This is the recipe for adding DINOv2 or CLIP features to each Gaussian, so a change can be labelled by semantic class.
- *Link:* arXiv:2312.03203
- *Implementation note:* Optional `stage_labels.py`.

**C6. LangSplat: 3D Language Gaussian Splatting.** M. Qin, W. Li, J. Zhou, H. Wang, H. Pfister. CVPR 2024.
- *Summary:* CLIP language features learned per Gaussian, with SAM hierarchy, for open-vocabulary queries.
- *Why it matters:* It enables text queries like "roof sheathing" or "concrete formwork" on a splat.
- *Link:* arXiv:2312.16084
- *Implementation note:* **4D LangSplat** (arXiv:2503.10437, CVPR 2025) extends it over time. Also-noted.

**C7. Language Embedded 3D Gaussians (LEGaussians).** J.-C. Shi, M. Wang, H.-B. Duan, S.-H. Guan. 2023 (arXiv; venue **unverified**).
- *Summary:* Quantized language features attached to Gaussians.
- *Link:* arXiv:2311.18482
- *Implementation note:* Also-noted.

### D. Point-cloud change-detection baselines

**D1. Lague, Brodu, Leroux, "Accurate 3D comparison of complex topography with terrestrial laser scanner: Application to the Rangitikei canyon (N-Z)".** ISPRS J. Photogramm. Remote Sens. 82:10–26, 2013.
- *Summary:* Introduces **M3C2**: distances along local normals at core points, each with a confidence interval (level of detection) built from roughness and registration error.
- *Why it matters:* It is the standard for signed 3D change with significance testing, and it handles vertical walls that a 2.5D DSM can't.
- *Link:* DOI 10.1016/j.isprsjprs.2013.04.009
- *Implementation note:* Available in py4dgeo (D4) or the CloudCompare M3C2 plugin. **C2C** (Girardeau-Montaut et al. 2005, ISPRS Archives XXXVI-3/W19; seen as a citation only) is the unsigned nearest-neighbour baseline.

**D2. Stilla & Xu, "Change detection of urban objects using 3D point clouds: A review".** ISPRS J. 197:228–255, 2023.
- *Summary:* A review of urban 3D change detection: DSM differencing, point-to-point and point-to-model distances, occupancy, and deep learning.
- *Why it matters:* An authoritative taxonomy to cite.
- *Link:* DOI 10.1016/j.isprsjprs.2023.01.010

**D3. Kharroubi, Poux, Ballouch, Hajji, Billen, "Three Dimensional Change Detection Using Point Clouds: A Review".** Geomatics 2(4), 2022. Open access.
- *Summary:* Reviews classical and machine/deep-learning 3D change detection, benchmark datasets (aerial, mobile, static) and evaluation metrics.
- *Link:* DOI 10.3390/geomatics2040025, https://www.mdpi.com/2673-7418/2/4/25

**D4. Anders et al., "py4dgeo: Open-source scientific software for topographic change analysis in 3D/4D geographic point clouds".** SoftwareX, 2026. Open access (gold).
- *Summary:* A Python library with a C++ core, providing registration, bitemporal change analysis including M3C2, and time-series 4D methods. It interoperates with PDAL, CloudCompare and LAS/LAZ.
- *Why it matters:* It is the most direct drop-in for `diff_epochs.py` and handles multi-epoch series natively.
- *Link:* DOI 10.1016/j.softx.2026.102670
- *Implementation note:* Installed with `pip install py4dgeo`. Sample points from the 2DGS mesh or DSM for each epoch.

**D5. de Gélis, Lefèvre, Corpetti, "Siamese KPConv: 3D multiple change detection from raw point clouds using deep learning".** ISPRS J. 197:274–291, 2023. Green open access via HAL.
- *Summary:* A Siamese KPConv network that classifies per-point multi-class change between two raw point clouds.
- *Why it matters:* This is the learned version of the 3D baseline. It needs labelled training data, which we don't have.
- *Link:* DOI 10.1016/j.isprsjprs.2023.02.001, https://hal.science/hal-04310696
- *Implementation note:* Later, if ever.

### E. AEC progress monitoring

**E1. Golparvar-Fard, Peña-Mora, Savarese, "Application of D4AR – A 4-Dimensional augmented reality model for automating construction progress monitoring data collection, processing and communication".** ITcon 14:129–153, 2009. Open access.
- *Summary:* It reconstructs as-built point clouds from unordered daily site photos with SfM and superimposes them on a 4D BIM, with traffic-light progress visualization and earned-value reporting.
- *Why it matters:* It is the founding pattern of "photos → 3D → compare against plan → percent complete".
- *Link:* https://www.itcon.org/2009/13
- *Follow-ups:* JCEM 2011 (DOI 10.1061/(ASCE)CO.1943-7862.0000371); CRC 2009 (DOI 10.1061/41020(339)5); J. Comput. Civ. Eng. 2015, "Automated Progress Monitoring Using Unordered Daily Construction Photographs and IFC-Based BIM" (DOI 10.1061/(ASCE)CP.1943-5487.0000205).

**E2. Bosché, "Automated recognition of 3D CAD model objects in laser scans and calculation of as-built dimensions for dimensional compliance control in construction".** Adv. Eng. Informatics, 2010.
- *Summary:* It registers laser scans to the design model and recognizes each object by the share of its surface covered by scan points.
- *Why it matters:* The surface-coverage rule ("enough of the element's surface is observed, so it's built") is the logic to reuse with a design envelope in place of a BIM model.
- *Link:* DOI 10.1016/j.aei.2009.08.006
- *Related:* Bosché et al. 2015, Scan-to-BIM plus Scan-vs-BIM for MEP (DOI 10.1016/j.autcon.2014.05.014).

**E3. A. Braun, S. Tuttas, Borrmann, Stilla, "Improving progress monitoring by fusing point clouds, semantic data and computer vision".** Autom. Constr., 2020. Green open access via mediaTUM.
- *Summary (from title and metadata; abstract not retrieved this session):* It fuses photogrammetric point clouds, BIM and schedule semantics, and image-based computer vision to improve element-level progress detection.
- *Why it matters:* It is the canonical TUM pipeline, and it shows that geometry alone misses occluded or thin elements.
- *Link:* DOI 10.1016/j.autcon.2020.103210, https://mediatum.ub.tum.de/1546027
- *Related:* Braun & Borrmann 2019, inverse photogrammetry plus BIM for auto-labelling site images (DOI 10.1016/j.autcon.2019.102879).

**E4. Reja, Varghese, Ha, "Computer vision-based construction progress monitoring".** Autom. Constr., 2022. Green open access via the Cambridge repository. A review.
- *Link:* DOI 10.1016/j.autcon.2022.104245
- *Related reviews:* Ekanayake et al. 2021, interior progress monitoring (DOI 10.1016/j.autcon.2021.103705); Rebolj et al. 2017, point-cloud quality requirements for Scan-vs-BIM (DOI 10.1016/j.autcon.2017.09.021).

**E5. Jeon, Tran, Vo, Jeon, Park, Park, "Neural radiance fields for construction site scene representation and progress evaluation with BIM".** Autom. Constr., 2025. Closed access; abstract not retrieved.
- *Why it matters:* It is the first journal-level radiance-field progress evaluation.
- *Link:* DOI 10.1016/j.autcon.2025.106013

**E6. Kim, Seshan, Rowe, "Reconstructing Reality over Time: From Drone Capture to Timelapse Gaussian Splatting".** IEEE ISMAR-Adjunct, 2025. Closed access.
- *Summary:* Multi-day drone imagery is reconstructed into a timelapse 3DGS. Epochs are aligned automatically with GPS-guided spatial matching, geo-registration and multi-stage ICP, with no physical markers. It is demonstrated on a 30-day construction site with a web client.
- *Why it matters:* It is nearly the flypath use case: drone, construction, multi-epoch, web viewer. It validates the plan of GPS, then geo-registration, then ICP.
- *Link:* DOI 10.1109/ismar-adjunct68609.2025.00299

**E7. Chen, Vlaminck, Allebosch, Philips, Luong, "BIM-Align".** ISARC 2026.
- *Summary:* 3DGS of the as-built site with Sim(3) BIM-to-as-built alignment. It reports 9.18 cm 3D error, which is worse than the manual baseline.
- *Link:* http://www.iaarc.org/publications/fulltext/ISARC2026_1266.pdf
- *Implementation note:* It shows the error to expect from automated alignment.

**E8. Chowdhury, Adesanya, Chittoor Mohammed, Gill, Grewal, "GEMA: Video-driven Gaussian splatting for as-built building geometry with energy simulation".** Autom. Constr., 2026 (authors per OpenAlex; abstract not opened).
- *Summary:* 2DGS on drone video of residential buildings to get as-built geometry.
- *Link:* DOI 10.1016/j.autcon.2026.106981

**E9. Ersöz & Pekcan, "UAV-based automated earthwork progress monitoring using deep learning with image inpainting".** Autom. Constr., 2025. Metadata only.
- *Link:* DOI 10.1016/j.autcon.2025.106211
- *Implementation note:* Relevant to excavation and backfill stages.

**E10. Bhushan, Shean, Alexandrov, Henderson, "Automated digital elevation model (DEM) generation from very-high-resolution Planet SkySat triplet stereo and video imagery".** ISPRS J., 2021. Hybrid open access.
- *Summary:* An open-source workflow (Ames Stereo Pipeline based) refines SkySat-C camera models against a reference DEM without manual GCPs. It produces DEMs with 2 m posting at <1–2 m relative and <2–3 m absolute vertical accuracy, and differencing detected about 5–15 m of snow and glacier change.
- *Why it matters:* It sets the floor for SkySat use: earthworks and building mass, not framing. The LiDAR DEM can serve as the reference DEM.
- *Link:* DOI 10.1016/j.isprsjprs.2020.12.012

**Commercial practice (vendor pages opened):**
- **Buildots** (buildots.com/product): 360 hard-hat cameras plus drones and scans, compared by AI against BIM and schedule. Reports percent complete by element, trade and location in 24–36 hours, with manual entry for work that can't be seen.
- **OpenSpace Track** (openspace.ai/products/progress-tracking): weekly 360 or drone captures, AI plus expert verification. Reports percent complete and installed quantities. **"No BIM required"**: you supply a task breakdown spreadsheet of components per trade and phase, and partial items are estimated from context.
- **Doxel** (doxel.ai/technology): VSLAM of 360 video within the BIM. Machine learning recognizes "more than 85 stages of construction", defined per component in its DICE ontology.
- **DroneDeploy cut/fill comparison** (help article; seen in search summary only, **unverified** detail): compares the current map with a previous flight or a design surface for cut, fill and net volume, and recommends RTK/PPK or GCPs.
- **Planet SkySat** (docs.planet.com/data/imagery/skysat/, updated Oct 8, 2026): 15 satellites, revisit up to 10× per day, 50 cm ortho, frame, stereo and video collection, RPCs in Basic products, and video frames "for 3D reconstruction". **Winter caution:** Northern Hemisphere tasking drops from about November through February because of the 20° solar-elevation minimum. The tri-stereo specifics (about 53° convergence, ≥75 km² minimum, <10 m RMSE) came from a search summary and are **unverified**.

---

## Methods comparison

| Method | Inputs | Lighting robustness | Compute | Tooling | Fit for Kaslo |
|---|---|---|---|---|---|
| Naive splat nearest neighbour (position/colour) | Two 3DGS `.ply` files in a common frame | Poor (colour baked in) | Low | numpy/scipy KD-tree | **Don't.** Measured 0.110 mIoU (GS-Diff) |
| GS-Diff primitive matching | Two 3DGS/PGSR models plus COLMAP poses | Medium (DC colour still lit) | Medium (GPU) | Code not released | Later; watch for the code |
| GS-Pool object-level | Two 3DGS models, photos, SAM2, DINOv3 | Medium (about 1% false alarms when relit) | 2–6 min per pair on a 4090 | Release status unverified | Later, for "which object changed" |
| Render-then-compare (3DGS-CD, MV3DCD, O-SCD) | Reference 3DGS plus new photos and poses | Medium–low | Low–medium | Research repos | Quick checks from sparse photos |
| Continual update (CL-Splats, GaussianUpdate) | Reference 3DGS plus new sparse capture | Medium | Medium | Research repos | Optional "living model" |
| **DSM differencing (DoD)** | Per-epoch DSM (2DGS/PGSR) plus LiDAR 1 m DEM | **High** (geometry only) | Very low | GDAL/rasterio, ties into the existing brief | **Core.** Volumes, earthworks, roof heights |
| **M3C2 on splat-sampled points** | Points from meshes or depth per epoch | High | Low–medium (CPU) | py4dgeo, CloudCompare | **Core.** Walls, signed change with significance |
| C2C / C2M / Hausdorff | Points or mesh | High | Low | CloudCompare, Open3D, trimesh | QA against a design envelope; C2C unsigned, so less useful |
| Voxel occupancy differencing | Meshes or points voxelized at 10–20 cm | High | Low | Open3D or numpy | **Core** for percent complete against the envelope |
| Semantic features per Gaussian (DINOv2/CLIP, Feature 3DGS, LangSplat) | 3DGS plus photos plus foundation model | Medium–high (features are lighting-tolerant) | High (distillation) | Research repos | Optional stage-labelling layer |
| SkySat stereo DSM or ortho change | Tri-stereo or ortho, LiDAR DEM as reference | High for geometry | Medium (ASP) | Ames Stereo Pipeline, Planet API | Coarse in-between epochs, except Nov–Feb |

---

## Recommended minimal flypath pipeline for each epoch

1. **Capture.** Fly the same Mini 5 Pro mission each epoch (same altitude, overlap and time of day; ideally the same sun azimuth, around solar noon). Survey 4–6 permanent GCPs, or reuse fixed features such as road paint and bedrock.
2. **Reconstruct.** Run COLMAP, then gsplat. The existing `build_rad.sh` stays for the viewer splat. Add a **2DGS** run (`simple_trainer_2dgs.py`) with `app_opt` or `bilateral_grid` on, for geometry.
3. **Register.** GPS/EXIF prior → GCP Sim(3) → ENU (the same origin `build_3dtiles.sh` uses) → ICP fine-alignment on a stable-terrain mask against the LiDAR DEM and against epoch 0. Record the residual RMSE; it becomes the level of detection.
4. **Derive.** Rasterize a DSM (for example 10 cm, max-z per cell from mesh vertices or rendered depth) and sample a point cloud (for example 2–5 cm) from the mesh.
5. **Diff.**
   - (a) DoD against the previous epoch and against the LiDAR DEM, masked by level of detection, giving cut, fill and net volume.
   - (b) M3C2 on core points with py4dgeo, giving signed 3D change and significance.
   - (c) Voxel occupancy against the design envelope, giving percent volumetric fill.
6. **Suppress false positives.** Mask vegetation (ExG index or LiDAR classes), require a minimum blob area and |Δ| above the level of detection, and drop low-observation regions (few views or high uncertainty).
7. **Report.** Show per-stage checklist status (manual or semi-automatic at first) together with percent fill. Output GeoJSON or COG diffs for the CesiumJS viewer. Use SkySat only as an in-between flag from March to October.

---

## Next steps (proposals only; no repo changes were made)

- `splat/train_geom.sh`: run gsplat `simple_trainer_2dgs.py` on the same COLMAP model, with `--app_opt` or bilateral grid on and depth/normal regularization.
- `splat/register_epoch.py`: GCP Sim(3) plus Open3D point-to-plane ICP against the LiDAR DEM points (or epoch 0) on a stable mask, in ENU. Writes `epochs/<date>/transform.json` and the RMSE.
- `splat/epoch_dsm.py`: from the 2DGS mesh or depth to a COG DSM plus a sampled LAZ point cloud.
- `splat/diff_epochs.py`: DoD and volumes (reusing the formulas from the 10-31 brief), M3C2 via py4dgeo, and voxel occupancy against `design/envelope.geojson`. Outputs COG, GeoJSON and CSV.
- `splat/progress.py`: a stage checklist YAML (excavation → … → cladding), with cost weights, combined with percent fill to give percent complete.
- `splat/stage_labels.py` (later): DINOv2 or CLIP features per Gaussian, or GS-Pool once its code is out.
- `viewer.html`: a `?diff=<epochA>..<epochB>` overlay showing a DoD colour ramp and M3C2 points in CesiumJS.
- `docs/research/epoch-change-detection.md`: a copy of this digest.
- Test it on two existing October flights before the next one. An unchanged pair gives the empirical false-positive floor.

## Unverified or caveats
- Venues taken from memory or only from another paper's reference list: C-NeRF (none found), SWAG, GS-W, GOF, LEGaussians, NeRF-W (CVPR 2021), 3DGS-CD (RA-L 2025, from the GS-Pool references), Gaussian Mapping for Evolving Scenes (CVPR 2026, from the GS-Pool references).
- Code: GS-Diff's isn't released ("upon acceptance"). GS-Pool's release status is unverified. Spherical-GOF's code is "will be released".
- Abstracts not retrieved (metadata only): Braun et al. 2020, Reja et al. 2022, Jeon et al. 2025, Ersoz & Pekcan 2025.
- Girardeau-Montaut 2005 (C2C) was seen as a citation only.
- DroneDeploy cut/fill details and the SkySat tri-stereo specs come from search summaries.
- All 3DGS change-detection benchmarks (PASLCD, CL-Splats scenes) are object-scale, not aerial construction. Transfer to a Kaslo drone site is untested.
